"""Read/write analysis results in Supabase Postgres (tables from sql/analysis_tables.sql).

Needs DATABASE_URL in ../.env. Everything is keyed by businesses.bd_id.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def connect():
    con = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=20)
    con.execute("set search_path = public, extensions")
    register_vector(con)
    return con


def read_sql(sql, params=None):
    with connect() as con:
        cur = con.execute(sql, params)
        cols = [d.name for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)


# ---------------------------------------------------------------- businesses
def load_businesses():
    return read_sql("select * from business_full order by bd_id")


# ---------------------------------------------------------------- embeddings
def load_embeddings(model):
    """-> (bd_ids array, embeddings matrix) or (None, None) if nothing stored."""
    with connect() as con:
        with con.cursor(binary=True) as cur:
            rows = cur.execute("select bd_id, embedding from business_embeddings where model = %s order by bd_id",
                               (model,)).fetchall()
    if not rows:
        return None, None
    return np.array([r[0] for r in rows]), np.vstack([np.asarray(r[1].to_numpy()) for r in rows]).astype(np.float32)


def save_embeddings(model, bd_ids, docs, emb):
    with connect() as con:
        con.execute("delete from business_embeddings where model = %s", (model,))
        with con.cursor(binary=True) as cur:
            with cur.copy("copy business_embeddings (bd_id, model, doc, embedding) from stdin with (format binary)") as cp:
                cp.set_types(["bigint", "text", "text", "vector"])
                for b, d, e in zip(bd_ids, docs, emb):
                    cp.write_row([int(b), model, d, np.asarray(e, dtype=np.float32)])
        con.commit()


# ---------------------------------------------------------------- clusters
def load_clusters(run):
    df = read_sql("select bd_id, km, ward, hdb, x, y from business_clusters where run = %s order by bd_id", (run,))
    return df if len(df) else None


def save_clusters(run, df):
    """df columns: bd_id, km, ward, hdb, x, y"""
    with connect() as con:
        con.execute("delete from business_clusters where run = %s", (run,))
        with con.cursor() as cur:
            with cur.copy("copy business_clusters (run, bd_id, km, ward, hdb, x, y) from stdin") as cp:
                for r in df.itertuples(index=False):
                    cp.write_row([run, int(r.bd_id), int(r.km), int(r.ward), int(r.hdb), float(r.x), float(r.y)])
        con.commit()


# ---------------------------------------------------------------- cluster labels
LABEL_KEYS = ["name", "description", "business_model", "offer_class", "coherence"]


def load_labels(run, method="km"):
    df = read_sql("select * from cluster_labels where run = %s and method = %s order by cluster", (run, method))
    return {int(r.cluster): {k: getattr(r, k) for k in LABEL_KEYS} for r in df.itertuples()} if len(df) else None


def save_labels(run, method, labels, labelled_by):
    with connect() as con:
        con.execute("delete from cluster_labels where run = %s and method = %s", (run, method))
        for c, v in labels.items():
            coh = v.get("coherence")
            con.execute(
                "insert into cluster_labels (run, method, cluster, name, description, business_model, offer_class, "
                "coherence, labelled_by) values (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (run, method, int(c), v.get("name"), v.get("description"), str(v.get("business_model") or ""),
                 str(v.get("offer_class") or ""), int(coh) if str(coh).isdigit() else None, labelled_by))
        con.commit()


# ---------------------------------------------------------------- small artifacts
def get_artifact(key):
    df = read_sql("select value from analysis_artifacts where key = %s", (key,))
    return df.value[0] if len(df) else None


def put_artifact(key, value):
    with connect() as con:
        con.execute("insert into analysis_artifacts (key, value) values (%s, %s) "
                    "on conflict (key) do update set value = excluded.value, created_at = now()",
                    (key, json.dumps(value, default=float)))
        con.commit()
