"""End-to-end verification test for Pure-Local Notes RAG (Chunking + FAISS + Local Ollama LLM)."""
import io
import os
import sys

# Ensure backend directory is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx import Document as DocxDocument
from pptx import Presentation
from rag_service import LocalVectorStore, ask_notes, ingest_files, summarize_notes

TEST_WS = "test_rag_verification"


class MemUpload(io.BytesIO):
    def __init__(self, data: bytes, name: str):
        super().__init__(data)
        self.name = name


def make_sample_pptx() -> MemUpload:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Operating Systems: Deadlocks"
    slide.placeholders[1].text = (
        "A deadlock occurs when a set of processes are blocked because each process holds a resource "
        "and waits for another resource held by another process. Coffman's four necessary conditions "
        "for deadlock are: Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait."
    )
    buf = io.BytesIO()
    prs.save(buf)
    return MemUpload(buf.getvalue(), "OS_Chapter_3.pptx")


def make_sample_docx() -> MemUpload:
    doc = DocxDocument()
    doc.add_heading("Virtual Memory & Paging", level=1)
    doc.add_paragraph(
        "Paging is a memory management scheme that eliminates the need for contiguous allocation of physical memory. "
        "Physical memory is divided into fixed-size blocks called frames, and logical memory is divided into blocks "
        "of the same size called pages. The Translation Lookaside Buffer (TLB) is a high-speed hardware cache "
        "used to reduce page table lookup latency."
    )
    buf = io.BytesIO()
    doc.save(buf)
    return MemUpload(buf.getvalue(), "OS_Memory_Notes.docx")


def run_tests():
    # Clean slate
    LocalVectorStore(TEST_WS).clear()

    # 1. Ingest PPTX + DOCX + TXT folder paths
    txt_file = MemUpload(
        b"CPU Scheduling Algorithms: Round Robin uses a fixed time quantum (q) for preemptive multitasking.",
        "Scheduling.txt",
    )
    uploads = [make_sample_pptx(), make_sample_docx(), txt_file]
    rel_paths = ["OS_Notes/OS_Chapter_3.pptx", "OS_Notes/OS_Memory_Notes.docx", "OS_Notes/Scheduling.txt"]

    ingest_res = ingest_files(TEST_WS, uploads, rel_paths)
    print("[1] Ingest Result:", ingest_res["status"])
    assert ingest_res["status"]["total_files"] == 3, "Expected 3 indexed files"
    assert ingest_res["status"]["total_chunks"] >= 3, "Expected >= 3 chunks"

    # 2. In-Context Question
    res_in = ask_notes(TEST_WS, "What are the four necessary conditions for deadlock?")
    print("\n[2] In-Context Question Result:")
    print("  found_in_context:", res_in["found_in_context"])
    print("  best_score:", res_in.get("best_score"))
    print("  answer:", res_in["answer"])
    print("  sources:", [f"{s['source']} ({s['location']})" for s in res_in["sources"]])
    assert res_in["found_in_context"] is True, "Expected in-context question to be answered"
    assert any(k in res_in["answer"].lower() for k in ["mutual exclusion", "circular wait", "hold and wait"])

    # 2b. Broad Document-Level Basic Question
    res_broad = ask_notes(TEST_WS, "give me about this pdf in 5 line")
    print("\n[2b] Broad Question Result:")
    print("  found_in_context:", res_broad["found_in_context"])
    print("  answer:", res_broad["answer"])
    assert res_broad["found_in_context"] is True, "Expected broad question about uploaded files to be answered"

    # 3. Out-of-Context Question (Strict Guardrail)
    res_out = ask_notes(TEST_WS, "Who won the 2022 FIFA World Cup in Qatar?")
    print("\n[3] Out-of-Context Question Result:")
    print("  found_in_context:", res_out["found_in_context"])
    print("  best_score:", res_out.get("best_score"))
    print("  answer:", res_out["answer"])
    assert res_out["found_in_context"] is False, "Expected out-of-context question to be rejected!"
    assert "context not present" in res_out["answer"].lower()

    # 4. Notes Summarization
    res_sum = summarize_notes(TEST_WS)
    print("\n[4] Summarization Result:")
    print("  success:", res_sum["success"])
    print("  sources_used:", res_sum["sources_used"])
    print("  summary preview:", res_sum["summary"][:300].replace("\n", " "))
    assert res_sum["success"] is True and len(res_sum["summary"]) > 40

    # Clean up test workspace
    LocalVectorStore(TEST_WS).clear()
    print("\nALL LOCAL RAG TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
