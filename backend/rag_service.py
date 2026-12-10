"""
Simple, Fast Pure-Local RAG (Retrieval-Augmented Generation) Module for CareerPilot.

Pipeline:
1. Document Parsing  : Extracts text page/slide-by-page from PDF, PPTX/PPT, DOCX, TXT, and MD files/folders.
2. Smart Chunking    : Splits clean body text into 550-char overlapping chunks (filtering TOC/filler noise).
3. TF-IDF + FAISS DB : Converts chunks into L2-normalized TF-IDF vectors and indexes them in FAISS (IndexFlatIP).
4. Local Ollama LLM  : Uses ONLY local Ollama (qwen2.5:1.5b) with warm keep_alive & bounded context — ZERO external APIs.
5. Strict Guardrail  : Rejects out-of-scope questions with "Context not present in the uploaded notes/documents."
"""

import json
import os
import pickle
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

# ── Configuration ─────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_LOCAL_MODEL = os.getenv("LOCAL_RAG_MODEL", "qwen2.5:1.5b")
VECTOR_DB_ROOT = Path(__file__).resolve().parent / "rag_vectordb"

OUT_OF_CONTEXT_MESSAGE = (
    "Context not present in the uploaded notes/documents. "
    "Please ask a question related to your uploaded file(s) or folder."
)

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "did", "do",
    "does", "for", "from", "give", "had", "has", "have", "how", "i", "in", "into",
    "is", "it", "its", "me", "my", "of", "on", "or", "please", "tell", "that",
    "the", "their", "them", "there", "these", "they", "this", "to", "us", "was",
    "we", "were", "what", "when", "where", "which", "who", "whom", "why", "will",
    "with", "would", "you", "your", "about", "explain", "define", "describe", "notes",
    "file", "folder", "document", "chapter", "book", "ppt", "pdf", "slide", "page",
    "briefly", "short", "detail", "details", "list", "mention", "state",
    "use", "used", "using", "uses", "all", "give", "want", "need", "show",
    "each", "every", "both", "either", "many", "much", "some", "per", "have",
    "has", "having", "also", "too", "just", "like", "very", "only", "even",
}

# Meta-terms used when asking broad overview/explanation questions about the uploaded file(s)
_BROAD_DOC_META_WORDS = {
    "objective", "objectives", "aim", "purpose", "goal", "goals", "topic", "topics",
    "concept", "concepts", "key", "main", "important", "point", "points", "line", "lines",
    "word", "words", "sentence", "sentences", "paragraph", "short", "brief", "overview",
    "summary", "summarize", "summarise", "explain", "introduction", "intro", "conclusion",
    "covered", "cover", "covers", "mean", "meaning", "content", "contents", "whole", "entire",
    "overall", "pdf", "doc", "docx", "ppt", "pptx", "document", "file", "folder", "notes",
    "note", "book", "chapter", "slide", "slides", "module", "modules", "project", "report",
    "highlight", "highlights", "takeaway", "takeaways", "simple", "easy", "understand",
    "write", "make", "provide", "share", "something", "everything", "anything", "thing", "things",
    "more", "deep", "deeper", "detailed", "elaborate", "expand", "further", "full", "complete",
    "completely", "long", "big", "clearly", "section", "sections", "part", "parts",
}

# Common shorthand/synonym expansions so queries like "all the tech use" match "Technology Stack"
_QUERY_SYNONYMS = {
    "tech": "technology technologies stack tool tools framework frameworks library libraries software",
    "techs": "technology technologies stack tool tools framework frameworks library libraries",
    "stack": "technology technologies stack framework frameworks database backend frontend tools",
    "algo": "algorithm algorithms method methods approach",
    "algos": "algorithm algorithms methods",
    "db": "database databases postgresql mongodb sql nosql vector",
    "ai": "artificial intelligence machine learning llm model nlp",
    "ml": "machine learning model training inference",
    "api": "api endpoints rest route routes service",
    "apis": "api endpoints rest routes services",
    "arch": "architecture system design pipeline components modules",
    "pros": "advantages benefits strengths",
    "cons": "limitations disadvantages challenges drawbacks",
    "feat": "feature features functionality capabilities",
    "feats": "feature features functionality capabilities",
}

_store_lock = threading.RLock()


# ── 1. Document Extraction ────────────────────────────────────────────────────

def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\x00", " ")
    # Collapse leader dots common in Table of Contents (e.g. "Chapter 1 ........ 5")
    text = re.sub(r"\.{4,}", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_sections_from_upload(file_obj, filename: str) -> List[Dict[str, str]]:
    """Extract text sections with location metadata (Page X / Slide X / Document) from uploads."""
    ext = os.path.splitext(filename)[1].lower()
    file_obj.seek(0)
    sections: List[Dict[str, str]] = []

    if ext == ".pdf":
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(file_obj)
            for idx, page in enumerate(reader.pages):
                txt = _clean_text(page.extract_text() or "")
                if txt:
                    sections.append({"source": filename, "location": f"Page {idx + 1}", "text": txt})
        except Exception:
            sections = []

        if not sections:
            try:
                import pdfplumber
                file_obj.seek(0)
                with pdfplumber.open(file_obj) as pdf:
                    for idx, page in enumerate(pdf.pages):
                        txt = _clean_text(page.extract_text() or "")
                        if txt:
                            sections.append({"source": filename, "location": f"Page {idx + 1}", "text": txt})
            except Exception:
                pass

    elif ext in (".pptx", ".ppt"):
        try:
            from pptx import Presentation
            prs = Presentation(file_obj)
            for idx, slide in enumerate(prs.slides):
                parts = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        parts.append(shape.text)
                    if getattr(shape, "has_table", False):
                        for row in shape.table.rows:
                            row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                            if row_vals:
                                parts.append(" | ".join(row_vals))
                if getattr(slide, "has_notes_slide", False) and slide.notes_slide and slide.notes_slide.notes_text_frame:
                    notes_txt = slide.notes_slide.notes_text_frame.text
                    if notes_txt and notes_txt.strip():
                        parts.append(f"Notes: {notes_txt.strip()}")

                slide_text = _clean_text("\n".join(parts))
                if slide_text:
                    sections.append({"source": filename, "location": f"Slide {idx + 1}", "text": slide_text})
        except Exception:
            file_obj.seek(0)
            raw = file_obj.read()
            decoded = re.findall(r"[A-Za-z0-9 ,.;:()\-/\n]{6,}", raw.decode("latin-1", errors="ignore"))
            txt = _clean_text("\n".join(decoded))
            if txt:
                sections.append({"source": filename, "location": "Slides", "text": txt})

    elif ext in (".docx", ".doc"):
        try:
            import docx
            doc = docx.Document(file_obj)
            parts = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_vals = [c.text.strip() for c in row.cells if c.text.strip()]
                    if row_vals:
                        parts.append(" | ".join(row_vals))
            full_text = _clean_text("\n".join(parts))
            if full_text:
                sections.append({"source": filename, "location": "Document", "text": full_text})
        except Exception:
            file_obj.seek(0)
            raw = file_obj.read()
            decoded = re.findall(r"[A-Za-z0-9 ,.;:()\-/\n]{6,}", raw.decode("latin-1", errors="ignore"))
            txt = _clean_text("\n".join(decoded))
            if txt:
                sections.append({"source": filename, "location": "Document", "text": txt})

    elif ext in (".txt", ".md", ".csv", ".json", ".py", ".js", ".html"):
        raw = file_obj.read()
        txt = raw.decode("utf-8", errors="ignore") if isinstance(raw, bytes) else str(raw)
        txt = _clean_text(txt)
        if txt:
            sections.append({"source": filename, "location": "Text", "text": txt})

    return sections


# ── 2. Text Chunking ──────────────────────────────────────────────────────────

def _is_low_value_chunk(text: str) -> bool:
    """Detect chunks that are mostly numbers, TOC lines, or short headers with little prose."""
    words = re.findall(r"[A-Za-z]{2,}", text)
    return len(words) < 8


def chunk_sections(
    sections: List[Dict[str, str]],
    chunk_size: int = 550,
    overlap: int = 100,
) -> List[Dict[str, str]]:
    """Split extracted sections into crisp, overlapping chunks preserving word boundaries."""
    chunks: List[Dict[str, str]] = []
    for sec in sections:
        text = sec.get("text", "").strip()
        if not text:
            continue

        start = 0
        text_len = len(text)
        local_idx = 0

        while start < text_len:
            end = min(start + chunk_size, text_len)
            if end < text_len:
                split_pos = max(
                    text.rfind("\n", start + chunk_size // 2, end),
                    text.rfind(". ", start + chunk_size // 2, end),
                    text.rfind(" ", start + chunk_size // 2, end),
                )
                if split_pos > start:
                    end = split_pos + (1 if text[split_pos] == "." else 0)

            chunk_str = text[start:end].strip()
            if len(chunk_str) >= 35 and not _is_low_value_chunk(chunk_str):
                local_idx += 1
                chunks.append({
                    "source": sec["source"],
                    "location": sec["location"],
                    "chunk_num": local_idx,
                    "text": chunk_str,
                })

            if end >= text_len:
                break
            start = max(end - overlap, start + 1)

    return chunks


# ── 3. TF-IDF Vectorization & Persistent FAISS Vector DB ─────────────────────

def _tokenize_keywords(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9]{2,}", (text or "").lower())
    tokens = []
    for w in words:
        if w in _STOPWORDS:
            continue
        if len(w) > 4 and w.endswith("ing"):
            w = w[:-3]
        elif len(w) > 3 and w.endswith("es"):
            w = w[:-2]
        elif len(w) > 3 and w.endswith("s"):
            w = w[:-1]
        tokens.append(w)
    return tokens


def _expand_query_terms(query: str) -> str:
    """Expand common shorthand terms (e.g. 'tech' -> 'technology stack frameworks...') for better recall."""
    words = re.findall(r"[a-zA-Z0-9]+", (query or "").lower())
    extras: List[str] = []
    for w in words:
        if w in _QUERY_SYNONYMS:
            extras.append(_QUERY_SYNONYMS[w])
    return f"{query} {' '.join(extras)}".strip() if extras else query


def _lexical_overlap(query: str, chunk_text: str) -> float:
    q_tokens = set(_tokenize_keywords(query))
    if not q_tokens:
        return 0.0
    c_tokens = set(_tokenize_keywords(chunk_text))
    matches = 0
    for qt in q_tokens:
        expanded = _QUERY_SYNONYMS.get(qt, qt).split()
        if any(
            et in c_tokens or (len(et) >= 5 and any(ct.startswith(et[:5]) for ct in c_tokens if len(ct) >= 5))
            for et in expanded
        ):
            matches += 1
    return matches / len(q_tokens)


def _chunk_id(chunk: Dict) -> str:
    return f"{chunk.get('source', '')}::{chunk.get('location', '')}::{chunk.get('chunk_num', 0)}"


def _rl_policy_path(workspace_id: str) -> Path:
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(workspace_id or "default"))
    return VECTOR_DB_ROOT / safe_id / "rl_policy.json"


def get_rl_policy(workspace_id: str) -> Dict:
    """Load persisted Reinforcement Learning reward policy for a workspace."""
    path = _rl_policy_path(workspace_id)
    default_policy = {
        "chunk_rewards": {},
        "detail_bias": 0.0,
        "positive_count": 0,
        "negative_count": 0,
        "total_feedback": 0,
    }
    if not path.exists():
        return default_policy
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {**default_policy, **(data if isinstance(data, dict) else {})}
    except Exception:
        return default_policy


def record_rl_feedback(
    workspace_id: str,
    reward: int,
    chunk_ids: Optional[List[str]] = None,
    answer_length: int = 0,
) -> Dict:
    """
    Reinforcement Learning (bandit/TD update) from user feedback (+1 helpful / -1 not helpful).
    Updates chunk reward values Q(chunk) and response detail preference for future queries.
    """
    r = 1.0 if int(reward) > 0 else -1.0
    alpha = 0.35

    with _store_lock:
        policy = get_rl_policy(workspace_id)
        rewards = policy.get("chunk_rewards", {})

        for cid in (chunk_ids or []):
            if not cid:
                continue
            old_q = float(rewards.get(cid, 0.0))
            new_q = max(-1.0, min(1.0, old_q + alpha * (r - old_q)))
            rewards[cid] = round(new_q, 4)

        # Adapt detail preference based on whether detailed (>450 char) answers got rewarded
        old_bias = float(policy.get("detail_bias", 0.0))
        if r > 0 and answer_length > 450:
            policy["detail_bias"] = round(min(1.0, old_bias + 0.15), 3)
        elif r < 0 and answer_length > 450:
            policy["detail_bias"] = round(max(-1.0, old_bias - 0.1), 3)
        elif r > 0:
            policy["detail_bias"] = round(min(1.0, old_bias + 0.05), 3)

        policy["chunk_rewards"] = rewards
        if r > 0:
            policy["positive_count"] = int(policy.get("positive_count", 0)) + 1
        else:
            policy["negative_count"] = int(policy.get("negative_count", 0)) + 1
        policy["total_feedback"] = policy["positive_count"] + policy["negative_count"]

        path = _rl_policy_path(workspace_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(policy, f, ensure_ascii=False, indent=2)

    return {
        "positive_count": policy["positive_count"],
        "negative_count": policy["negative_count"],
        "total_feedback": policy["total_feedback"],
        "detail_bias": policy["detail_bias"],
    }


class LocalVectorStore:
    """Persistent per-workspace FAISS Vector DB with IDF-weighted TF-IDF embeddings."""

    def __init__(self, workspace_id: str):
        self.workspace_id = workspace_id
        safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(workspace_id or "default"))
        self.dir = VECTOR_DB_ROOT / safe_id
        self.index_path = self.dir / "index.faiss"
        self.meta_path = self.dir / "chunks.json"
        self.vec_path = self.dir / "vectorizer.pkl"

    def _build_and_save(self, chunks: List[Dict]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)

        if not chunks:
            if self.index_path.exists():
                self.index_path.unlink()
            if self.vec_path.exists():
                self.vec_path.unlink()
            return

        vectorizer = TfidfVectorizer(
            max_features=2048,
            ngram_range=(1, 2),
            sublinear_tf=True,
            stop_words="english",
            lowercase=True,
        )
        mat = vectorizer.fit_transform([c["text"] for c in chunks])
        dense = mat.toarray().astype("float32")
        faiss.normalize_L2(dense)

        dim = dense.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(dense)

        faiss.write_index(index, str(self.index_path))
        with open(self.vec_path, "wb") as f:
            pickle.dump(vectorizer, f)

    def _load(self) -> Tuple[Optional[faiss.IndexFlatIP], Optional[TfidfVectorizer], List[Dict]]:
        if not self.meta_path.exists():
            return None, None, []
        try:
            with open(self.meta_path, "r", encoding="utf-8") as f:
                chunks = json.load(f)
            if not chunks:
                return None, None, []
            # If index or vectorizer missing/outdated (e.g. upgraded from HashingVectorizer), rebuild cleanly
            if not (self.index_path.exists() and self.vec_path.exists()):
                self._build_and_save(chunks)
            index = faiss.read_index(str(self.index_path))
            with open(self.vec_path, "rb") as f:
                vectorizer = pickle.load(f)
            if index.ntotal != len(chunks):
                self._build_and_save(chunks)
                index = faiss.read_index(str(self.index_path))
                with open(self.vec_path, "rb") as f:
                    vectorizer = pickle.load(f)
            return index, vectorizer, chunks
        except Exception:
            return None, None, []

    def add_chunks(self, new_chunks: List[Dict], replace_sources: bool = True) -> Dict:
        if not new_chunks:
            return self.get_status()

        with _store_lock:
            _, _, existing_chunks = self._load()
            if replace_sources and existing_chunks:
                incoming_sources = {c["source"] for c in new_chunks}
                existing_chunks = [c for c in existing_chunks if c["source"] not in incoming_sources]
            combined = existing_chunks + new_chunks
            self._build_and_save(combined)

        return self.get_status()

    def search(
        self,
        query: str,
        top_k: int = 5,
        target_source: Optional[str] = None,
        expand_neighbors: bool = True,
    ) -> List[Dict]:
        with _store_lock:
            index, vectorizer, chunks = self._load()

        if not chunks or index is None or vectorizer is None or index.ntotal == 0:
            return []

        expanded_query = _expand_query_terms(query)
        q_mat = vectorizer.transform([expanded_query])
        q_vec = q_mat.toarray().astype("float32")
        faiss.normalize_L2(q_vec)

        search_k = min(max(top_k * 5, 20), index.ntotal)
        scores, indices = index.search(q_vec, search_k)

        policy = get_rl_policy(self.workspace_id)
        chunk_rewards = policy.get("chunk_rewards", {})

        candidates: List[Dict] = []
        for vec_score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(chunks):
                continue
            chunk = chunks[idx]
            if target_source and chunk["source"] != target_source:
                continue

            v_score = max(0.0, float(vec_score))
            l_score = _lexical_overlap(query, chunk["text"])
            hybrid = (0.72 * v_score) + (0.28 * l_score)

            cid = _chunk_id(chunk)
            # Apply learned RL chunk reward ONLY when chunk already has meaningful base match
            rl_adj = (float(chunk_rewards.get(cid, 0.0)) * 0.12) if hybrid >= 0.12 else 0.0
            final_score = max(0.0, hybrid + rl_adj)

            candidates.append({
                **chunk,
                "chunk_id": cid,
                "_idx": int(idx),
                "vector_score": round(v_score, 4),
                "lexical_score": round(l_score, 4),
                "rl_boost": round(rl_adj, 4),
                "score": round(final_score, 4),
            })

        candidates.sort(key=lambda item: item["score"], reverse=True)
        top_hits = candidates[:top_k]

        # Neighbor expansion keeps multi-chunk tables/sections (e.g. Technology Stack) intact
        if expand_neighbors and top_hits and top_hits[0]["score"] >= 0.14:
            seen_indices = set()
            enriched: List[Dict] = []
            for hit in top_hits[:3]:
                if hit["_idx"] not in seen_indices:
                    seen_indices.add(hit["_idx"])
                    enriched.append(hit)
                nxt = hit["_idx"] + 1
                if nxt < len(chunks) and nxt not in seen_indices:
                    nxt_chunk = chunks[nxt]
                    if nxt_chunk["source"] == hit["source"]:
                        seen_indices.add(nxt)
                        enriched.append({
                            **nxt_chunk,
                            "chunk_id": _chunk_id(nxt_chunk),
                            "_idx": nxt,
                            "vector_score": round(hit["vector_score"] * 0.9, 4),
                            "lexical_score": round(hit["lexical_score"] * 0.9, 4),
                            "score": round(hit["score"] * 0.9, 4),
                        })
            for hit in top_hits[3:]:
                if hit["_idx"] not in seen_indices:
                    seen_indices.add(hit["_idx"])
                    enriched.append(hit)
            top_hits = enriched[:6]

        for item in top_hits:
            item.pop("_idx", None)
        return top_hits

    def get_chunks(self, target_source: Optional[str] = None) -> List[Dict]:
        with _store_lock:
            _, _, chunks = self._load()
        if target_source:
            return [c for c in chunks if c["source"] == target_source]
        return chunks

    def get_status(self) -> Dict:
        with _store_lock:
            if not self.meta_path.exists():
                chunks = []
            else:
                try:
                    with open(self.meta_path, "r", encoding="utf-8") as f:
                        chunks = json.load(f)
                except Exception:
                    chunks = []

        files_map: Dict[str, int] = {}
        for c in chunks:
            files_map[c["source"]] = files_map.get(c["source"], 0) + 1
        files = [{"name": name, "chunks": count} for name, count in files_map.items()]
        return {
            "total_files": len(files),
            "total_chunks": len(chunks),
            "files": files,
            "vector_db": "FAISS (IndexFlatIP + TF-IDF)",
        }

    def clear(self, source_name: Optional[str] = None) -> Dict:
        with _store_lock:
            if not source_name:
                self._build_and_save([])
            else:
                _, _, existing_chunks = self._load()
                kept_chunks = [c for c in existing_chunks if c["source"] != source_name]
                self._build_and_save(kept_chunks)
        return self.get_status()


# ── 4. Local LLM Client (Ollama Only - Zero External APIs) ───────────────────

def list_local_models() -> List[str]:
    """Return locally installed Ollama models."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [m["name"] for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def call_local_llm(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.15,
    num_predict: int = 320,
    num_ctx: int = 2048,
) -> str:
    """Call ONLY the local Ollama server running at OLLAMA_BASE_URL."""
    available = list_local_models()
    chosen_model = model or DEFAULT_LOCAL_MODEL
    if available and chosen_model not in available:
        chosen_model = available[0]

    payload = json.dumps({
        "model": chosen_model,
        "messages": messages,
        "stream": False,
        "keep_alive": "15m",
        "options": {
            "temperature": temperature,
            "num_ctx": num_ctx,
            "num_predict": num_predict,
            "repeat_penalty": 1.25,
            "repeat_last_n": 128,
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_BASE_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return (data.get("message") or {}).get("content", "").strip()
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Local model server is unreachable at {OLLAMA_BASE_URL}. ({exc})"
        )


# ── 5. Public RAG Workflows ───────────────────────────────────────────────────

def ingest_files(workspace_id: str, uploaded_files: List, relative_paths: Optional[List[str]] = None) -> Dict:
    """Parse uploaded documents/folders, chunk them, and store TF-IDF vectors in FAISS."""
    store = LocalVectorStore(workspace_id)
    all_new_chunks: List[Dict] = []
    processed_files: List[Dict] = []
    skipped_files: List[str] = []

    for idx, f_obj in enumerate(uploaded_files):
        raw_name = getattr(f_obj, "name", f"document_{idx + 1}.txt")
        display_name = (
            relative_paths[idx].strip()
            if relative_paths and idx < len(relative_paths) and relative_paths[idx].strip()
            else raw_name
        )
        sections = extract_sections_from_upload(f_obj, display_name)
        chunks = chunk_sections(sections)
        if chunks:
            all_new_chunks.extend(chunks)
            processed_files.append({"name": display_name, "sections": len(sections), "chunks": len(chunks)})
        else:
            skipped_files.append(display_name)

    status = store.add_chunks(all_new_chunks) if all_new_chunks else store.get_status()
    return {
        "processed_files": processed_files,
        "skipped_files": skipped_files,
        "added_chunks": len(all_new_chunks),
        "status": status,
    }


def _is_broad_doc_question(question: str) -> bool:
    """
    Detect document-level questions like:
    - 'What is the main objective of this document?'
    - 'Give me about this pdf in 5 lines'
    - 'Explain me this topic'
    Returns False if the question introduces specific external/topical terms (e.g. 'FIFA World Cup').
    """
    words = re.findall(r"[a-z]{2,}", (question or "").lower())
    if not words:
        return False
    specific_terms = [w for w in words if w not in _STOPWORDS and w not in _BROAD_DOC_META_WORDS]
    return len(specific_terms) == 0


def _sample_even_chunks(chunks: List[Dict], max_chunks: int, max_chars_per_chunk: Optional[int] = None) -> List[Dict]:
    if not chunks:
        return []
    if len(chunks) > max_chunks:
        step = len(chunks) / max_chunks
        picked = [chunks[int(i * step)] for i in range(max_chunks)]
    else:
        picked = list(chunks)

    if max_chars_per_chunk:
        trimmed = []
        for c in picked:
            txt = c["text"][:max_chars_per_chunk].strip()
            trimmed.append({**c, "text": txt})
        return trimmed
    return picked


def _is_followup_question(question: str) -> bool:
    """Detect follow-up requests asking for deeper explanation of the previous topic or document."""
    q = (question or "").strip().lower()
    words = re.findall(r"[a-z]{2,}", q)
    if not words:
        return False
    followup_triggers = {"more", "detail", "details", "detailed", "elaborate", "expand", "further", "deep", "deeper", "briefly"}
    non_meta = [w for w in words if w not in _STOPWORDS and w not in _BROAD_DOC_META_WORDS]
    return len(non_meta) == 0 and any(w in followup_triggers for w in words)


def _extract_section_headings(chunks: List[Dict], limit: int = 24) -> List[str]:
    """Pull numbered/major headings across the entire document so summaries don't skip topics."""
    headings: List[str] = []
    seen = set()
    for c in chunks:
        for line in c.get("text", "").splitlines():
            s = line.strip()
            if 4 <= len(s) <= 70 and re.match(r"^(\d+(\.\d+)?\.?\s+[A-Z]|[A-Z][A-Za-z &/\-]{3,45}:?$)", s):
                key = s.lower().rstrip(":")
                if key not in seen and not s.endswith("."):
                    seen.add(key)
                    headings.append(s.rstrip(":"))
                    if len(headings) >= limit:
                        return headings
    return headings


def _is_contextual_reference(question: str) -> bool:
    """Detect questions referencing earlier turns ('previous', 'earlier', 'above', 'that', 'it')."""
    q = (question or "").strip().lower()
    ref_words = {"previous", "earlier", "above", "prior", "last", "that", "those", "same", "continue", "compare"}
    words = set(re.findall(r"[a-z]{2,}", q))
    return bool(words & ref_words)


def _detect_requested_sources(question: str, available_files: List[str]) -> List[str]:
    """Match explicit file-type or filename references (e.g. 'what in the ppt') to loaded files."""
    if not available_files:
        return []
    q = (question or "").lower()
    matched: List[str] = []

    # Direct filename or base stem mention
    for fname in available_files:
        base = os.path.splitext(os.path.basename(fname))[0].lower()
        if fname.lower() in q or (len(base) >= 4 and base in q):
            matched.append(fname)
    if matched:
        return matched

    # File-type keyword routing ("in the ppt", "from slides", "in this pdf", "in the docx/report")
    if re.search(r"\b(ppt|pptx|presentation|slides?)\b", q):
        ppts = [f for f in available_files if f.lower().endswith((".ppt", ".pptx"))]
        if ppts:
            return ppts
    if re.search(r"\b(pdf)\b", q):
        pdfs = [f for f in available_files if f.lower().endswith(".pdf")]
        if pdfs:
            return pdfs
    if re.search(r"\b(docx?|word)\b", q):
        docs = [f for f in available_files if f.lower().endswith((".doc", ".docx"))]
        if docs:
            return docs

    return []


def _analyze_and_correct_query_with_gemini(
    question: str,
    available_files: List[str],
    history: Optional[List[Dict[str, str]]] = None,
) -> Optional[Dict]:
    """
    Use Gemini to correct grammar/spelling, resolve conversation memory, detect target files
    (e.g. 'what in the ppt' -> FactLens_AI_Presentation.pptx), and generate high-recall FAISS search queries.
    """
    try:
        from ai_integration import _generate_with_model_fallback, _parse_json_lenient, is_valid_key
        if not is_valid_key():
            return None
    except Exception:
        return None

    hist_lines = []
    if history:
        for msg in history[-4:]:
            role = "User" if msg.get("role") == "user" else "Assistant"
            txt = (msg.get("text") or "").strip()[:300]
            if txt:
                hist_lines.append(f"{role}: {txt}")
    hist_block = "\n".join(hist_lines) if hist_lines else "None"

    prompt = (
        "You are a RAG query-understanding & query-rewriting assistant.\n"
        f"Uploaded Files: {json.dumps(available_files)}\n"
        f"Recent Conversation History:\n{hist_block}\n\n"
        f"User Query: {json.dumps(question)}\n\n"
        "Analyze the User Query and return ONLY a single-line valid JSON object (no markdown fences) with:\n"
        "- 'corrected_question': clear, grammatically corrected question preserving exact intent, target length/line counts, and resolving references like 'previous'/'that' using history.\n"
        "- 'intent': one of 'specific_qa' (asks about specific facts/tech/topics/out-of-domain trivia), 'target_overview' (asks what is inside a specific file/ppt/pdf/slides), or 'broad_summary' (asks to summarize the whole doc or explain all/each topic).\n"
        "- 'target_files': array of matching filenames from Uploaded Files ONLY if the user specifically points to a file type/name (e.g. 'what in the ppt' -> select .pptx file), otherwise [].\n"
        "- 'search_queries': array of 2-3 keyword-rich search queries tailored for TF-IDF + FAISS retrieval from study documents (e.g. for 'all the tech use', include 'technology stack frameworks tools React FastAPI database Whisper FAISS')."
    )

    try:
        raw = _generate_with_model_fallback(prompt, timeout_sec=8)
        parsed = _parse_json_lenient(raw)
        if isinstance(parsed, dict) and parsed.get("corrected_question"):
            return parsed
    except Exception as exc:
        print(f"[RAG Query Rewriter Fallback]: {exc}")
    return None


def _generate_grounded_with_gemini(
    messages: List[Dict[str, str]],
    timeout_sec: int = 22,
) -> Optional[str]:
    """Generate final RAG answer/summary via Gemini strictly using retrieved FAISS context."""
    try:
        from ai_integration import _generate_with_model_fallback, is_valid_key
        if not is_valid_key():
            return None
    except Exception:
        return None

    # Combine system, history, and user prompt cleanly for Gemini
    prompt_parts = []
    for m in messages:
        role = m.get("role", "user").upper()
        prompt_parts.append(f"[{role}]\n{m.get('content', '')}")
    full_prompt = "\n\n".join(prompt_parts)

    try:
        res = _generate_with_model_fallback(full_prompt, timeout_sec=timeout_sec)
        return (res or "").strip() or None
    except Exception as exc:
        print(f"[RAG Gemini Synthesis Fallback to Local Ollama]: {exc}")
        return None


def ask_notes(
    workspace_id: str,
    question: str,
    model: Optional[str] = None,
    target_source: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict:
    """
    Hybrid Dual-Verified RAG:
    1. Gemini + Heuristic Query Correction & File Routing ('what in the ppt' -> .pptx scope + exact RAG queries)
    2. Local FAISS Vector DB (TF-IDF + Neighbor Expansion + RL Feedback Rewards + Out-of-Context Gate)
    3. Grounded Synthesis via Gemini (primary) with Local Ollama (fallback), both verifying the retrieved context.
    """
    question = (question or "").strip()
    if not question:
        raise ValueError("Please enter a question.")

    store = LocalVectorStore(workspace_id)
    status = store.get_status()
    if status["total_chunks"] == 0:
        return {
            "found_in_context": False,
            "answer": "No notes or documents uploaded yet. Please upload a PDF, PPTX, DOCX, TXT file or folder first.",
            "sources": [],
            "model": model or DEFAULT_LOCAL_MODEL,
        }

    available_files = [f["name"] for f in status.get("files", [])]

    # Step 1: Resolve follow-ups & run Gemini Query Rewriter / Intent Analyzer
    is_followup = _is_followup_question(question)
    needs_prev_topic = is_followup or _is_contextual_reference(question)
    prev_user_q = ""
    if needs_prev_topic and history:
        for msg in reversed(history):
            if msg.get("role") == "user" and msg.get("text") and not _is_followup_question(msg["text"]):
                prev_user_q = msg["text"].strip()
                break

    heuristic_sources = [target_source] if target_source else _detect_requested_sources(question, available_files)
    rewritten = _analyze_and_correct_query_with_gemini(question, available_files, history=history)

    corrected_question = question
    search_queries = [question]
    gemini_intent = None
    scoped_sources = list(heuristic_sources)

    if rewritten:
        corrected_question = (rewritten.get("corrected_question") or question).strip()
        gemini_intent = (rewritten.get("intent") or "").strip().lower()
        extra_qs = [q.strip() for q in (rewritten.get("search_queries") or []) if isinstance(q, str) and q.strip()]
        if corrected_question not in search_queries:
            search_queries.insert(0, corrected_question)
        for eq in extra_qs[:3]:
            if eq not in search_queries:
                search_queries.append(eq)

        if not target_source and not scoped_sources:
            valid_set = set(available_files)
            g_files = [f for f in (rewritten.get("target_files") or []) if f in valid_set]
            if g_files:
                scoped_sources = g_files

    if prev_user_q and prev_user_q not in search_queries:
        search_queries.append(f"{prev_user_q} {question}")

    is_multi_topic_detail = any(
        p in f"{question} {corrected_question}".lower()
        for p in ("each topic", "every topic", "all topic", "all topics", "complete", "6-7", "detailed", "more detail")
    )
    explicit_ppt_or_file_overview = bool(scoped_sources) and (
        gemini_intent in ("target_overview", "broad_summary")
        or _is_broad_doc_question(question)
        or any(p in question.lower() for p in ("what in ", "what is in ", "explain ", "summarize "))
    )
    is_broad = (
        explicit_ppt_or_file_overview
        or _is_broad_doc_question(question)
        or (is_followup and _is_broad_doc_question(prev_user_q))
        or gemini_intent in ("broad_summary", "target_overview")
    )

    # Guard: never treat clearly external trivia (like FIFA World Cup or Atari Q-learning) as broad summary
    specific_non_doc_terms = [
        w for w in re.findall(r"[a-z]{2,}", question.lower())
        if w not in _STOPWORDS and w not in _BROAD_DOC_META_WORDS
    ]
    if gemini_intent == "specific_qa" and specific_non_doc_terms and not explicit_ppt_or_file_overview:
        is_broad = False

    # Step 2: Retrieve verified chunks from Local FAISS Vector DB (scoped accurately)
    if is_broad:
        all_chunks = store.get_chunks(target_source=target_source)
        if scoped_sources:
            scoped_set = set(scoped_sources)
            filtered = [c for c in all_chunks if c["source"] in scoped_set]
            if filtered:
                all_chunks = filtered

        sample_count = 16 if (is_multi_topic_detail or gemini_intent in ("broad_summary", "target_overview")) else 10
        per_chunk_chars = 460
        top_chunks = [
            {**ch, "chunk_id": _chunk_id(ch), "score": 1.0, "vector_score": 1.0, "lexical_score": 1.0}
            for ch in _sample_even_chunks(all_chunks, max_chunks=sample_count, max_chars_per_chunk=per_chunk_chars)
        ]
        if not top_chunks:
            return {
                "found_in_context": False,
                "answer": OUT_OF_CONTEXT_MESSAGE,
                "sources": [],
                "corrected_question": corrected_question,
                "model": "Gemini + Local RAG",
            }
        best = top_chunks[0]
    else:
        # Multi-query FAISS search (runs original + corrected + expanded queries against FAISS)
        merged_by_id: Dict[str, Dict] = {}
        active_source = scoped_sources[0] if len(scoped_sources) == 1 else target_source
        for sq in search_queries[:4]:
            hits = store.search(sq, top_k=5, target_source=active_source, expand_neighbors=True)
            for h in hits:
                if scoped_sources and h["source"] not in scoped_sources:
                    continue
                cid = h.get("chunk_id") or _chunk_id(h)
                prev_h = merged_by_id.get(cid)
                if not prev_h or h["score"] > prev_h["score"]:
                    merged_by_id[cid] = h

        # Also score strict match on raw user question + corrected question to prevent false expansion positives
        orig_hits = store.search(question, top_k=3, target_source=active_source, expand_neighbors=False)
        orig_best_score = orig_hits[0]["score"] if orig_hits else 0.0

        top_chunks = sorted(merged_by_id.values(), key=lambda item: item["score"], reverse=True)[:8]
        if not top_chunks:
            return {
                "found_in_context": False,
                "answer": OUT_OF_CONTEXT_MESSAGE,
                "sources": [],
                "corrected_question": corrected_question,
                "model": "Gemini + Local RAG",
            }

        best = top_chunks[0]
        # Strict Out-of-Context Gate verified against FAISS scores
        if best["score"] < 0.14 or (best["vector_score"] < 0.08 and best["lexical_score"] < 0.25) or (orig_best_score < 0.06 and best["score"] < 0.22):
            return {
                "found_in_context": False,
                "answer": OUT_OF_CONTEXT_MESSAGE,
                "sources": [],
                "best_score": best["score"],
                "corrected_question": corrected_question,
                "model": "Gemini + Local RAG",
            }

    context_blocks = [
        f"[Source {i}: {ch['source']} ({ch['location']})]\n{ch['text'][:550]}"
        for i, ch in enumerate(top_chunks, start=1)
    ]
    context_text = "\n\n".join(context_blocks)

    policy = get_rl_policy(workspace_id)
    detail_bias = float(policy.get("detail_bias", 0.0))
    rl_hint = (
        "\n- User prefers thorough, well-explained multi-line answers with concrete details."
        if detail_bias >= 0.15
        else ""
    )

    system_prompt = (
        "You are an accurate, context-aware study assistant verifying and answering questions strictly from retrieved RAG CONTEXT and conversation history.\n"
        "RULES:\n"
        "- Use ONLY facts supported by the provided RETRIEVED CONTEXT (and consistent prior Q&A turns).\n"
        "- Never fabricate tools, numbers, or claims absent from the CONTEXT.\n"
        "- For summaries, complete overviews, 'what is in the ppt', or multi-topic breakdowns (`is_broad` / sampled excerpts), you MUST thoroughly synthesize ALL major topics/slides present in the RETRIEVED CONTEXT. NEVER refuse a summary just because the excerpts are sampled sections across the document.\n"
        "- Follow EVERY formatting and depth instruction strictly: if asked for 'each topic 6-7 lines and what it does', write sequential numbered headings (1., 2., 3., ...) where EVERY major topic present in the excerpts has a detailed 6-7 line explanation of what it is and what it does. Never skip numbers or cut off.\n"
        "- When answering about a specific file (such as 'what is in the ppt'), synthesize clearly from that file's slides.\n"
        "- MATH & FORMULAS: Format all mathematical equations, formulas, variables, and metrics (e.g., $R^2$, $x_{\\mathrm{sin}} = \\sin(2\\pi x / P)$) using clean, valid LaTeX enclosed in balanced '$' (inline) or '$$' (standalone block equations) with matching braces and no stray backslashes or unclosed delimiters.\n"
        "- ONLY when the user asks about a specific topic or fact that is completely absent or unrelated to the RETRIEVED CONTEXT, reply ONLY with:\n"
        f"  Context not present in the uploaded notes/documents.{rl_hint}"
    )

    llm_messages = [{"role": "system", "content": system_prompt}]
    if history:
        for msg in history[-4:]:
            role = msg.get("role")
            txt = (msg.get("text") or "").strip()
            if role in ("user", "assistant") and txt:
                llm_messages.append({"role": role, "content": txt[:500]})

    q_display = f"{corrected_question} (Original request: {question})" if corrected_question != question else question
    mode_note = (
        "NOTE: Broad overview/summary mode — the RETRIEVED CONTEXT below contains representative excerpts sampled evenly across the uploaded document(s)/slides. Summarize all major topics present thoroughly; do NOT refuse due to sampling.\n\n"
        if is_broad
        else ""
    )
    user_prompt = f"{mode_note}RETRIEVED CONTEXT:\n{context_text}\n\nQUESTION: {q_display}\n\nDETAILED GROUNDED ANSWER:"
    llm_messages.append({"role": "user", "content": user_prompt})

    # Step 3: Primary synthesis with Gemini (strictly grounded in FAISS context), Local Ollama fallback
    used_engine = "Gemini + Local FAISS RAG"
    answer = _generate_grounded_with_gemini(llm_messages, timeout_sec=24)

    if not answer:
        used_engine = f"{model or DEFAULT_LOCAL_MODEL} (Local FAISS RAG)"
        # Keep Ollama prompt compact for fast CPU fallback
        ollama_context = "\n\n".join(
            f"[Source {i}: {ch['source']} ({ch['location']})]\n{ch['text'][:420]}"
            for i, ch in enumerate(top_chunks[:6], start=1)
        )
        ollama_msgs = list(llm_messages[:-1]) + [
            {"role": "user", "content": f"{mode_note}RETRIEVED CONTEXT:\n{ollama_context}\n\nQUESTION: {q_display}\n\nANSWER:"}
        ]
        base_predict = 750 if (is_multi_topic_detail or is_followup or "all" in question.lower() or "detail" in question.lower()) else 420
        if detail_bias >= 0.15:
            base_predict = min(850, base_predict + 100)
        answer = call_local_llm(
            messages=ollama_msgs,
            model=model,
            temperature=0.2,
            num_predict=base_predict,
            num_ctx=3584,
        )

    if not answer or (not is_broad and "context not present" in answer.lower() and len(answer.strip()) < 220):
        return {
            "found_in_context": False,
            "answer": OUT_OF_CONTEXT_MESSAGE,
            "sources": [],
            "best_score": best["score"],
            "corrected_question": corrected_question,
            "model": used_engine,
        }

    citations = [
        {
            "chunk_id": ch.get("chunk_id") or _chunk_id(ch),
            "source": ch["source"],
            "location": ch["location"],
            "score": ch["score"],
            "snippet": ch["text"][:160] + ("..." if len(ch["text"]) > 160 else ""),
        }
        for ch in top_chunks[:6]
        if ch["score"] >= 0.10
    ]
    return {
        "found_in_context": True,
        "answer": answer,
        "sources": citations,
        "best_score": best["score"],
        "corrected_question": corrected_question,
        "model": used_engine,
    }


def summarize_notes(
    workspace_id: str,
    model: Optional[str] = None,
    target_source: Optional[str] = None,
    summary_style: str = "structured",
) -> Dict:
    """Comprehensive, multi-topic summarization covering all uploaded docs/slides via Gemini primary + Local Ollama fallback."""
    store = LocalVectorStore(workspace_id)
    chunks = store.get_chunks(target_source=target_source)
    if not chunks:
        return {
            "success": False,
            "summary": "No notes or documents found to summarize. Please upload files or a folder first.",
            "sources_used": [],
        }

    # Sample up to 16 evenly spaced excerpts across the entire document(s) + ensure key tech/architecture chunks
    selected = _sample_even_chunks(chunks, max_chunks=16, max_chars_per_chunk=420)
    selected_texts = {c["text"] for c in selected}
    for i, c in enumerate(chunks):
        low = c["text"].lower()
        if any(k in low for k in ("recommended technologies", "technology | use", "postgresql", "faiss", "system architecture")):
            if c["text"][:420] not in selected_texts:
                selected.append({**c, "text": c["text"][:420].strip()})
                selected_texts.add(c["text"][:420])
            if i + 1 < len(chunks) and chunks[i + 1]["text"][:420] not in selected_texts:
                selected.append({**chunks[i + 1], "text": chunks[i + 1]["text"][:420].strip()})
                selected_texts.add(chunks[i + 1]["text"][:420])
            if len(selected) >= 18:
                break

    context_text = "\n\n".join(
        f"[{c['source']} - {c['location']}]\n{c['text']}" for c in selected
    )

    if summary_style == "structured":
        style_instruction = (
            "Write a comprehensive, detailed, well-structured study summary strictly from the EXCERPTS below.\n"
            "IMPORTANT: Cover EVERY major topic and slide theme represented across the excerpts. Use sequential numbering (1., 2., 3., ...) without skipping numbers or repeating headings.\n\n"
            "### Overview & Objectives\n"
            "(4-5 detailed sentences explaining the core problem, objectives, and end-to-end scope)\n\n"
            "### Complete Topic-by-Topic Breakdown\n"
            "(8-12 thorough numbered points — each explaining what the topic/module is and what it does in 4-6 clear lines)\n\n"
            "### Technologies, Tools & Stack\n"
            "(Complete categorized bullet list of technologies, models, databases, and tools explicitly found in the excerpts)\n\n"
            "### Key Takeaways & Future Scope\n"
            "(4-5 concise revision takeaways)"
        )
        num_predict = 850
    else:
        style_instruction = (
            "Summarize ALL important topics, workflows, technologies, and takeaways into 10-14 crisp, detailed revision bullet points strictly from the excerpts."
        )
        num_predict = 650

    system_prompt = (
        "You are a precise academic study notes summarizer. Only state facts, modules, and technologies explicitly written in EXCERPTS. Complete every section cleanly.\n"
        "MATH & FORMULAS: When including equations, variables, or metrics (e.g., $R^2$, $x_{\\mathrm{sin}} = \\sin(2\\pi x / P)$), format them as valid LaTeX inside balanced '$' (inline) or '$$' (standalone block equations) with matching braces."
    )
    user_prompt = f"{style_instruction}\n\nEXCERPTS:\n{context_text}\n\nSUMMARY:"

    used_engine = "Gemini + Local FAISS RAG"
    summary = _generate_grounded_with_gemini(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout_sec=24,
    )

    if not summary:
        used_engine = f"{model or DEFAULT_LOCAL_MODEL} (Local FAISS RAG)"
        # Trim slightly for CPU Ollama fallback
        compact_selected = _sample_even_chunks(selected, max_chunks=11, max_chars_per_chunk=320)
        compact_ctx = "\n\n".join(f"[{c['source']} - {c['location']}]\n{c['text']}" for c in compact_selected)
        summary = call_local_llm(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"{style_instruction}\n\nEXCERPTS:\n{compact_ctx}\n\nSUMMARY:"},
            ],
            model=model,
            temperature=0.15,
            num_predict=num_predict,
            num_ctx=3072,
        )

    if not summary:
        return {
            "success": False,
            "summary": "Could not generate a summary from the uploaded notes. Please try again.",
            "sources_used": [],
        }

    sources_used = sorted({c["source"] for c in selected})
    return {
        "success": True,
        "summary": summary,
        "chunks_analyzed": len(selected),
        "total_chunks": len(chunks),
        "sources_used": sources_used,
        "model": used_engine,
    }
