"""
Phase 23: builds the RAG knowledge base — pulls text chunks from real project data sources,
embeds them with a sentence-transformer, and writes a FAISS index + parallel metadata file.

Sources used (and why):
  - backend/scripts/seed_data/landmarks.json   — the 24 trained landmarks, full detail
  - datasets/tourism/destinations.csv           — 5 real named Indian destinations (the file
    has 1000 rows but only 5 distinct names, each duplicated ~200x with randomized popularity
    noise — deduplicated by name before chunking)
  - datasets/tourism/kerala_karnataka_districts_tourism.csv — 720 real named places
  - datasets/budget/travel_cost_reference.csv   — per-city/tier cost reference
  - ai/rag/curated_travel_guidelines.md          — hand-authored general guidance (safety,
    culture, packing, language, money, food) — no dataset in datasets/ covers this

Deliberately NOT used: datasets/tourism/tourism_dataset.csv (anonymized placeholder location
names, not real places) and reviews.csv/users.csv/user_history.csv (synthetic demo records) —
consistent with this project's rule of never feeding fabricated/non-factual content into
anything presented to the user as real information.
"""

import json
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

REPO_ROOT = Path(__file__).resolve().parents[2]
LANDMARKS_JSON = REPO_ROOT / "backend" / "scripts" / "seed_data" / "landmarks.json"
DESTINATIONS_CSV = REPO_ROOT / "datasets" / "tourism" / "destinations.csv"
DISTRICTS_CSV = REPO_ROOT / "datasets" / "tourism" / "kerala_karnataka_districts_tourism.csv"
BUDGET_CSV = REPO_ROOT / "datasets" / "budget" / "travel_cost_reference.csv"
GUIDELINES_MD = Path(__file__).resolve().parent / "curated_travel_guidelines.md"

EMBEDDINGS_DIR = REPO_ROOT / "ai" / "embeddings"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def chunk_from_landmarks() -> list[dict]:
    chunks = []
    with open(LANDMARKS_JSON, encoding="utf-8") as f:
        landmarks = json.load(f)

    for lm in landmarks:
        name = lm["name"]
        overview = (
            f"{name} is located in {lm.get('city', '')}, {lm.get('state', '')}, India. "
            f"{lm.get('history', '')}"
        )
        chunks.append({"text": overview, "source": "landmark_history", "ref": name})

        if lm.get("architectural_style") or lm.get("builder") or lm.get("construction_year"):
            arch = (
                f"{name} was built by {lm.get('builder', 'unknown builders')} "
                f"({lm.get('construction_year', 'construction year unknown')}) "
                f"in the {lm.get('architectural_style', '')} style"
            )
            if lm.get("dynasty"):
                arch += f", during the {lm['dynasty']} era"
            arch += "."
            chunks.append({"text": arch, "source": "landmark_architecture", "ref": name})

        visitor_bits = []
        entry_fee = lm.get("entry_fee_inr")
        if isinstance(entry_fee, dict) and entry_fee:
            fee_bits = ", ".join(f"₹{v} for {k}" for k, v in entry_fee.items())
            visitor_bits.append(f"entry fee is {fee_bits}")
        if lm.get("opening_time") and lm.get("closing_time"):
            visitor_bits.append(f"open from {lm['opening_time']} to {lm['closing_time']}")
        if lm.get("best_season"):
            visitor_bits.append(f"best time to visit is {lm['best_season']}")
        if lm.get("average_visit_duration_hours"):
            visitor_bits.append(f"a typical visit takes about {lm['average_visit_duration_hours']} hours")
        if visitor_bits:
            chunks.append({
                "text": f"Visiting {name}: " + "; ".join(visitor_bits) + ".",
                "source": "landmark_visitor_info", "ref": name,
            })

        for tip in lm.get("travel_tips", []):
            chunks.append({"text": f"Travel tip for {name}: {tip}", "source": "landmark_tip", "ref": name})

        for faq in lm.get("faqs", []):
            chunks.append({
                "text": f"Q: {faq['question']} A: {faq['answer']} (about {name})",
                "source": "landmark_faq", "ref": name,
            })

        if lm.get("unesco_status"):
            chunks.append({"text": f"{name} is a UNESCO World Heritage Site.", "source": "landmark_unesco", "ref": name})

    return chunks


def chunk_from_destinations() -> list[dict]:
    # destinations.csv has only 5 distinct destinations, each duplicated ~200x with randomized
    # popularity noise (a data-generation artifact) — dedup by name or the index fills up with
    # near-identical redundant chunks that drown out the more numerous, genuinely varied sources.
    df = pd.read_csv(DESTINATIONS_CSV).drop_duplicates(subset="Name")
    chunks = []
    for _, row in df.iterrows():
        text = (
            f"{row['Name']} is a {row['Type']} destination in {row['State']}, India. "
            f"Best time to visit: {row['BestTimeToVisit']}."
        )
        chunks.append({"text": text, "source": "destination", "ref": row["Name"]})
    return chunks


def chunk_from_districts() -> list[dict]:
    df = pd.read_csv(DISTRICTS_CSV)
    chunks = []
    for _, row in df.iterrows():
        name = row["Name of the Place"]
        text = (
            f"{name} in {row['District']} district is known for: {row['Famous_For']}. "
            f"Popular activities: {row['Activities']}."
        )
        chunks.append({"text": text, "source": "district_place", "ref": name})
    return chunks


def chunk_from_budget() -> list[dict]:
    df = pd.read_csv(BUDGET_CSV)
    chunks = []
    for city, group in df.groupby("city"):
        parts = [f"Estimated daily travel costs in {city}, India:"]
        for _, row in group.iterrows():
            parts.append(
                f"[{row['tier']}] hotel ₹{row['hotel_per_night_inr']}/night, "
                f"food ₹{row['food_per_day_inr']}/day, "
                f"local transport ₹{row['local_transport_per_day_inr']}/day, "
                f"entry tickets ₹{row['entry_tickets_per_day_inr']}/day, "
                f"shopping ₹{row['shopping_per_day_inr']}/day."
            )
        chunks.append({"text": " ".join(parts), "source": "budget_reference", "ref": city})
    return chunks


def chunk_from_guidelines() -> list[dict]:
    text = GUIDELINES_MD.read_text(encoding="utf-8")
    sections = text.split("\n## ")
    chunks = []
    for section in sections:
        section = section.strip()
        if not section or section.startswith("<!--"):
            continue
        if not section.startswith("##"):
            section = "## " + section
        title, _, body = section.partition("\n")
        title = title.lstrip("#").strip()
        chunks.append({"text": f"{title}: {body.strip()}", "source": "travel_guideline", "ref": title})
    return chunks


def main():
    print("Building knowledge base chunks...")
    all_chunks = (
        chunk_from_landmarks()
        + chunk_from_destinations()
        + chunk_from_districts()
        + chunk_from_budget()
        + chunk_from_guidelines()
    )
    print(f"Total chunks: {len(all_chunks)}")
    for chunk in all_chunks:
        chunk["id"] = f"{chunk['source']}::{chunk['ref']}::{hash(chunk['text']) & 0xffffffff:x}"

    print(f"Loading embedding model: {EMBEDDING_MODEL} ...")
    model = SentenceTransformer(EMBEDDING_MODEL)

    texts = [c["text"] for c in all_chunks]
    embeddings = model.encode(texts, batch_size=64, show_progress_bar=True, convert_to_numpy=True)
    faiss.normalize_L2(embeddings)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings.astype(np.float32))

    EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(EMBEDDINGS_DIR / "faiss_index.bin"))

    with open(EMBEDDINGS_DIR / "chunks_metadata.json", "w", encoding="utf-8") as f:
        json.dump({"model": EMBEDDING_MODEL, "dim": dim, "chunks": all_chunks}, f, ensure_ascii=False)

    print(f"Wrote FAISS index ({index.ntotal} vectors, dim={dim}) and metadata to {EMBEDDINGS_DIR}")


if __name__ == "__main__":
    main()
