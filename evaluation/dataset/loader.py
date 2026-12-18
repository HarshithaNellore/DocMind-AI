from dataclasses import dataclass, field
import json
from pathlib import Path
import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document as LCDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter

DATASET_DIR = Path(__file__).resolve().parent
DOCUMENTS_PATH = DATASET_DIR / "documents.json"
CASES_PATH = DATASET_DIR / "cases.json"
EVAL_USER_ID = 0


@dataclass(frozen=True)
class EvaluationPage:
    page: int | None
    text: str


@dataclass(frozen=True)
class EvaluationDocument:
    doc_id: str
    filename: str
    file_type: str
    pages: list[EvaluationPage]


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    category: str
    doc_id: str
    question: str
    reference_answer: str
    relevant_evidence: list[str]
    answerable: bool
    expected_unavailable_behavior: str | None = None
    forbidden_substrings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EvaluationDataset:
    version: str
    documents: dict[str, EvaluationDocument]
    cases: list[EvaluationCase]


def load_evaluation_dataset() -> EvaluationDataset:
    """Load the version-controlled evaluation documents and ground-truth cases."""
    with open(DOCUMENTS_PATH, "r", encoding="utf-8") as f:
        raw_docs = json.load(f)
    with open(CASES_PATH, "r", encoding="utf-8") as f:
        raw_cases = json.load(f)

    documents: dict[str, EvaluationDocument] = {}
    for entry in raw_docs["documents"]:
        pages = [
            EvaluationPage(page=p.get("page"), text=p["text"])
            for p in entry["pages"]
        ]
        documents[entry["doc_id"]] = EvaluationDocument(
            doc_id=entry["doc_id"],
            filename=entry["filename"],
            file_type=entry["file_type"],
            pages=pages,
        )

    cases = [
        EvaluationCase(
            id=item["id"],
            category=item["category"],
            doc_id=item["doc_id"],
            question=item["question"],
            reference_answer=item["reference_answer"],
            relevant_evidence=list(item.get("relevant_evidence", [])),
            answerable=bool(item["answerable"]),
            expected_unavailable_behavior=item.get("expected_unavailable_behavior"),
            forbidden_substrings=list(item.get("forbidden_substrings", [])),
        )
        for item in raw_cases["cases"]
    ]

    return EvaluationDataset(
        version=raw_cases.get("dataset_version", raw_docs.get("dataset_version", "1.0.0")),
        documents=documents,
        cases=cases,
    )


def build_eval_chunks(
    dataset: EvaluationDataset,
    chunk_size: int = 512,
    chunk_overlap: int = 100,
) -> dict[str, list[LCDocument]]:
    """
    Split evaluation documents using the exact production RecursiveCharacterTextSplitter
    rules (separators=['\\n\\n', '\\n', ' ', '']) without touching user collections.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", " ", ""],
    )

    chunks_by_doc: dict[str, list[LCDocument]] = {}
    for doc_id, doc in dataset.documents.items():
        lc_docs = []
        for page_entry in doc.pages:
            metadata = {
                "source": doc.filename,
                "doc_id": doc.doc_id,
                "file_type": doc.file_type,
            }
            if page_entry.page is not None:
                metadata["page"] = page_entry.page
            lc_docs.append(LCDocument(page_content=page_entry.text, metadata=metadata))

        chunks = splitter.split_documents(lc_docs)
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
            chunk.metadata["chunk_id"] = f"{doc.doc_id}::chunk_{idx}"
            chunk.metadata["user_id"] = EVAL_USER_ID
        chunks_by_doc[doc_id] = chunks

    return chunks_by_doc


def resolve_relevant_chunk_ids(
    doc_chunks: list[LCDocument],
    relevant_evidence: list[str],
) -> list[str]:
    """Identify chunk_ids that contain at least one annotated ground-truth evidence span."""
    if not relevant_evidence:
        return []
    relevant_ids: list[str] = []
    for chunk in doc_chunks:
        text = chunk.page_content
        if any(evidence in text for evidence in relevant_evidence):
            relevant_ids.append(str(chunk.metadata["chunk_id"]))
    return relevant_ids


def create_isolated_chroma_store(
    chunks_by_doc: dict[str, list[LCDocument]],
    embeddings,
    persist_dir: str | None = None,
    collection_name: str = "eval_collection",
) -> Chroma:
    """Create and populate an isolated evaluation-only ChromaDB collection."""
    if persist_dir:
        client = chromadb.PersistentClient(path=persist_dir)
    else:
        client = chromadb.EphemeralClient()

    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    vector_store = Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=embeddings,
    )
    all_chunks = [chunk for doc_chunks in chunks_by_doc.values() for chunk in doc_chunks]
    if all_chunks:
        vector_store.add_documents(all_chunks)
    return vector_store
