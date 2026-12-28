"""CourtInsight add-on: AI prediction, prioritization, HPC performance, dashboard risk counts, About."""
import os, sqlite3, time
from datetime import date
import numpy as np, pandas as pd, streamlit as st
from joblib import Parallel, delayed
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
import database

AI_DB = "courtinsight_ai.db"   # extra data only; your case database is not altered
LEVELS = ["High", "Medium", "Low"]
FEATURES = ["case_type", "case_age_days", "days_since_hearing", "adjournments"]


def query(sql, rows=None):
    con = sqlite3.connect(AI_DB)
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS hearings(case_number TEXT PRIMARY KEY, last_hearing_date TEXT, adjournments INTEGER)")
            if rows is not None:
                con.executemany(sql, rows)
            else:
                return pd.read_sql_query(sql, con)
    finally:
        con.close()


def save_hearings(df):
    """Validate and upsert hearing details. Returns (saved, skipped)."""
    cases = database.get_all_cases()
    filed = dict(zip(cases.case_number, pd.to_datetime(cases.filing_date, errors="coerce")))
    good = []
    for r in df.to_dict("records"):
        num = str(r.get("case_number", "")).strip()
        heard = pd.to_datetime(r.get("last_hearing_date"), errors="coerce", format="mixed")
        adj = pd.to_numeric(r.get("adjournments"), errors="coerce")
        if num in filed and pd.notna(heard) and pd.notna(adj) and adj >= 0 and adj == int(adj) \
                and filed[num] <= heard <= pd.Timestamp.today():
            good.append((num, heard.date().isoformat(), int(adj)))
    query("INSERT OR REPLACE INTO hearings VALUES(?,?,?)", good)
    return len(good), len(df) - len(good)


def demo_query(rows=None):
    """Remembers which hearing details are invented demo values."""
    con = sqlite3.connect(AI_DB)
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS demo(case_number TEXT PRIMARY KEY, last_hearing_date TEXT, adjournments INTEGER)")
            if rows is not None:
                con.executemany("INSERT OR REPLACE INTO demo VALUES(?,?,?)", rows)
            else:
                return pd.read_sql_query("SELECT * FROM demo", con)
    finally:
        con.close()


def load_demo_hearings():
    """Fill invented values for pending cases that have none. Saved entries are kept."""
    cases = pending_cases()
    g, rows = np.random.default_rng(7), []
    for r in cases[cases.last_hearing_date.isna()].itertuples():
        age = int(r.case_age_days) if pd.notna(r.case_age_days) else -1
        if age >= 0:
            heard = date.today() - pd.Timedelta(days=int(g.integers(0, min(age, 500) + 1)))
            rows.append((r.case_number, heard.isoformat(), int(g.integers(0, 25))))
    query("INSERT OR REPLACE INTO hearings VALUES(?,?,?)", rows)
    demo_query(rows)
    return len(rows)


def warn_demo():
    keys = ["case_number", "last_hearing_date", "adjournments"]
    n = len(query("SELECT * FROM hearings").merge(demo_query(), on=keys).merge(pending_cases()[["case_number"]]))
    if n:
        st.warning(f"{n} pending case(s) use invented demo hearing details.")


def add_features(df, as_of):
    out = df.copy()
    filed = pd.to_datetime(out.filing_date, errors="coerce")
    heard = pd.to_datetime(out.last_hearing_date, errors="coerce")
    out["case_age_days"] = (as_of - filed).dt.days
    out["days_since_hearing"] = (as_of - heard).dt.days
    out["adjournments"] = pd.to_numeric(out.adjournments, errors="coerce")
    return out


def pending_cases():
    df = database.get_all_cases()
    df = df[df.case_status == "Pending"].merge(query("SELECT * FROM hearings"), on="case_number", how="left")
    return add_features(df, pd.Timestamp(date.today()))


def synthetic_data(n=900):
    """Invented training data. Labels follow a made-up rule plus noise."""
    g = np.random.default_rng(42)
    d = pd.DataFrame({"case_type": g.choice(database.CASE_TYPES, n),
                      "case_age_days": g.integers(30, 3000, n),
                      "days_since_hearing": g.integers(1, 500, n),
                      "adjournments": g.integers(0, 25, n)})
    s = d.case_age_days / 3000 + d.days_since_hearing / 500 + d.adjournments / 12 + g.normal(0, .25, n)
    d["delay_risk"] = pd.qcut(s, 3, labels=["Low", "Medium", "High"]).astype(str)
    return d


def train(data):
    data = data[data.delay_risk.isin(LEVELS)]
    counts = data.delay_risk.value_counts()
    if len(data) < 60 or len(counts) < 3 or counts.min() < 10:
        raise ValueError("Need at least 60 labelled rows, with 10 or more each of Low, Medium and High.")
    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], data.delay_risk, test_size=.25, stratify=data.delay_risk, random_state=42)
    prep = ColumnTransformer([
        ("type", OneHotEncoder(handle_unknown="ignore"), ["case_type"]),
        ("num", SimpleImputer(strategy="median"), FEATURES[1:])])
    model = Pipeline([("prep", prep), ("rf", RandomForestClassifier(n_estimators=150, min_samples_leaf=3, random_state=42))])
    model.fit(x_train, y_train)
    pred = model.predict(x_test)
    scores = {"Accuracy": accuracy_score(y_test, pred),
              "Precision": precision_score(y_test, pred, average="macro", zero_division=0),
              "Recall": recall_score(y_test, pred, average="macro", zero_division=0)}
    matrix = pd.DataFrame(confusion_matrix(y_test, pred, labels=LEVELS),
                          index=[f"Actual {l}" for l in LEVELS], columns=[f"Predicted {l}" for l in LEVELS])
    return model, scores, matrix


def predict(model):
    df = pending_cases().dropna(subset=["case_age_days", "days_since_hearing", "adjournments"])
    if df.empty:
        return df
    prob = model.predict_proba(df[FEATURES])
    df["predicted_risk"] = model.classes_[prob.argmax(axis=1)]
    df["confidence_%"] = (prob.max(axis=1) * 100).round(1)
    # priority score: model risk + adjournments (max 20) + case age (max 20)
    df["score"] = (df.predicted_risk.map({"High": 60, "Medium": 35, "Low": 10})
                   + df.adjournments.clip(upper=20) + (df.case_age_days / 365 * 4).clip(upper=20)).round(1)
    df["ai_priority"] = np.select([df.score >= 70, df.score >= 40], ["High", "Medium"], "Low")
    return df.sort_values("score", ascending=False)


@st.cache_resource(show_spinner="Training the demonstration model...")
def demo_model():
    return (*train(synthetic_data()), "Synthetic demonstration data")


def current():
    """Fresh predictions; trains on synthetic data automatically if nothing else was trained."""
    if "model" not in st.session_state:
        st.session_state["model"] = demo_model()
    return predict(st.session_state["model"][0])


def ai_page(ui):
    ui["page_header"]("🔮", "AI Prediction", "Random Forest estimate of delay risk. Not a legal decision or a hearing date.")
    st.subheader("1. Hearing details")
    if st.button("Fill missing details with demo values"):
        st.session_state.pop("hearing_editor", None)
        st.success(f"Added invented details for {load_demo_hearings()} case(s).")
    cases = pending_cases()
    if cases.empty:
        st.info("No pending cases. Add them in Update Database.")
    else:
        view = cases[["case_number", "last_hearing_date", "adjournments"]].copy()
        view["last_hearing_date"] = pd.to_datetime(view.last_hearing_date)
        edited = st.data_editor(view, hide_index=True, disabled=["case_number"], key="hearing_editor",
                                column_config={"last_hearing_date": st.column_config.DateColumn("Last hearing"),
                                               "adjournments": st.column_config.NumberColumn(min_value=0, step=1)})
        if st.button("Save hearing details"):
            st.success("Saved %d row(s). %d incomplete or invalid." % save_hearings(edited))
    up = st.file_uploader("Or upload CSV: case_number, last_hearing_date (YYYY-MM-DD), adjournments", type="csv", key="h_csv")
    if up and st.button("Import hearing details"):
        st.success("Saved %d row(s), skipped %d." % save_hearings(pd.read_csv(up, dtype=str)))

    st.subheader("2. Train and test the model")
    source = st.radio("Training data", ["Synthetic demonstration data", "My labelled historical CSV"])
    data = None
    if source.startswith("Synthetic"):
        data = synthetic_data()
        st.warning("Synthetic data is invented. Scores show the model learned a made-up rule, not real court behaviour.")
    else:
        f = st.file_uploader("Columns: case_type, filing_date, last_hearing_date, as_of_date, adjournments, delay_risk", type="csv", key="t_csv")
        st.caption("as_of_date is the date the case was observed, before its delay outcome was known.")
        if f:
            raw = pd.read_csv(f)
            need = {"case_type", "filing_date", "last_hearing_date", "as_of_date", "adjournments", "delay_risk"}
            if need - set(raw.columns):
                st.error("Missing columns: " + ", ".join(sorted(need - set(raw.columns))))
            else:
                data = add_features(raw, pd.to_datetime(raw.as_of_date, errors="coerce"))
    if st.button("Train model", type="primary", disabled=data is None):
        try:
            st.session_state["model"] = (*train(data), source)
        except ValueError as e:
            st.session_state.pop("model", None)
            st.error(str(e))
    current()
    _, scores, matrix, used = st.session_state["model"]
    st.caption(f"Trained on: {used}. Tested on 25% held-out rows.")
    for col, (name, value) in zip(st.columns(3), scores.items()):
        col.metric(name, f"{value:.1%}")
    st.dataframe(matrix)

    st.subheader("3. Predictions")
    df = current()
    warn_demo()
    if df.empty:
        st.info("No pending case has complete hearing details.")
        return
    st.caption(f"{len(cases) - len(df)} pending case(s) not predicted: hearing details missing.")
    out = df[["case_number", "case_type", "adjournments", "predicted_risk", "confidence_%"]]
    st.dataframe(out, hide_index=True)
    st.download_button("Save predictions as CSV", out.assign(training_data=used, predicted_on=date.today()).to_csv(index=False), "predictions.csv")


def priority_page(ui):
    ui["page_header"]("🎯", "Case Prioritization", "Pending cases, most urgent first.")
    df = current()
    warn_demo()
    if df.empty:
        st.info("Add hearing details on the AI Prediction page first.")
        return
    if st.session_state["model"][3].startswith("Synthetic"):
        st.warning("Based on synthetic training data. For demonstration only.")
    for col, level in zip(st.columns(3), LEVELS):
        col.metric(f"{level} priority", int((df.ai_priority == level).sum()))
    a, b, c = st.columns(3)
    text = a.text_input("Search case ID, number or title").strip().lower()
    types = b.multiselect("Case type", sorted(df.case_type.unique()))
    levels = c.multiselect("Priority", LEVELS)
    by = st.selectbox("Sort by", ["score", "adjournments", "case_age_days", "filing_date"])
    if text:
        hay = (df.case_id.astype(str) + " " + df.case_number + " " + df.case_title).str.lower()
        df = df[hay.str.contains(text, regex=False)]
    if types:
        df = df[df.case_type.isin(types)]
    if levels:
        df = df[df.ai_priority.isin(levels)]
    df = df.sort_values(by, ascending=by == "filing_date")
    st.dataframe(df[["case_id", "case_number", "case_type", "case_status", "filing_date", "adjournments",
                     "predicted_risk", "ai_priority", "score"]], hide_index=True)
    st.bar_chart(df.ai_priority.value_counts().reindex(LEVELS, fill_value=0))
    st.caption("Score = risk (High 60, Medium 35, Low 10) + adjournments (up to 20) + 4 per year of age (up to 20). "
               "High is 70 or more, Medium 40 or more.")


def analyse_batch(batch, work):
    """CPU-heavy simulated analysis of (age, adjournments) records."""
    total = 0.0
    for age, adj in batch:
        x = age + adj
        for i in range(work):
            x = (x * 31 + i) % 10007
        total += x
    return total


def benchmark(records, cores, work):
    size = max(1, len(records) // (cores * 4))
    batches = [records[i:i + size] for i in range(0, len(records), size)]
    t = time.perf_counter()
    seq = [analyse_batch(b, work) for b in batches]
    t_seq = time.perf_counter() - t
    t = time.perf_counter()
    par = Parallel(n_jobs=cores)(delayed(analyse_batch)(b, work) for b in batches)
    t_par = time.perf_counter() - t
    return t_seq, t_par, len(batches), seq == par


def large_file_summary(source, size=50000):
    """Count records chunk by chunk, so the whole file is never in memory at once."""
    totals, rows, chunks = [], 0, 0
    for chunk in pd.read_csv(source, usecols=["case_type", "case_status"], chunksize=size):
        totals.append(chunk.value_counts(["case_type", "case_status"]))
        rows, chunks = rows + len(chunk), chunks + 1
    table = pd.concat(totals).groupby(level=[0, 1]).sum().rename("cases").reset_index()
    return table, rows, chunks


def large_data_section():
    st.subheader("Large-scale court data processing")
    f = st.file_uploader("Large CSV with case_type and case_status columns", type="csv", key="big_csv")
    if f and st.button("Process in chunks"):
        try:
            start = time.perf_counter()
            table, rows, chunks = large_file_summary(f)
            st.success(f"{rows:,} rows processed in {chunks} chunk(s), {time.perf_counter() - start:.2f} s.")
            st.dataframe(table, hide_index=True)
        except ValueError as error:
            st.error(f"Could not read the file: {error}")


def hpc_page(ui):
    ui["page_header"]("⚡", "HPC Performance", "Sequential and parallel processing, timed on this machine.")
    cpus = os.cpu_count() or 1
    large_data_section()
    st.subheader("Sequential and parallel comparison")
    st.write(f"Logical CPU cores reported: **{cpus}**")
    n = st.select_slider("Records", [1000, 10000, 50000, 100000, 200000], 50000)
    work = st.select_slider("Work per record", [50, 200, 500, 1000], 200)
    cores = st.number_input("Worker processes", 1, min(cpus, 8), min(cpus, 4))
    if cores < 2:
        st.warning("A parallel comparison needs at least 2 workers on a multi-core machine, so speedup is not measured.")
    if st.button("Run comparison", type="primary", disabled=cores < 2):
        cases = database.get_all_cases()
        ages = (pd.Timestamp.today() - pd.to_datetime(cases.filing_date, errors="coerce")).dt.days.dropna()
        ages = ages.astype(int).tolist() or [365]
        records = [(ages[i % len(ages)], i % 20) for i in range(n)]
        with st.spinner("Running both versions..."):
            t_seq, t_par, count, same = benchmark(records, cores, work)
        speed = t_seq / t_par
        for col, (k, v) in zip(st.columns(4), [("Sequential", f"{t_seq:.3f} s"), ("Parallel", f"{t_par:.3f} s"),
                                               ("Speedup", f"{speed:.2f}x"), ("Efficiency", f"{speed / cores:.0%}")]):
            col.metric(k, v)
        st.bar_chart(pd.DataFrame({"seconds": [t_seq, t_par]}, index=["Sequential", "Parallel"]))
        st.write(f"{n:,} records in {count} batches. Results identical: **{same}**.")
        if speed > 1:
            st.success("Parallel was faster in this run.")
        else:
            st.warning("Parallel was not faster: process start-up and data transfer cost more than was saved.")
    st.caption("Records repeat your case ages to simulate a large workload. Parallel processing runs independent "
               "batches on several cores at once, which helps when each batch has enough computation. "
               "Speedup = sequential time / parallel time. Efficiency = speedup / workers.")


ABOUT = {
 "Introduction and problem": "CourtInsight records court cases and studies delay. Large backlogs make it hard to see which pending cases need attention.",
 "Objectives": "Store case data, show the backlog, estimate delay risk, order pending cases and measure parallel processing.",
 "Existing and proposed system": "Existing: registers and spreadsheets reviewed by hand. Proposed: one database with validation, a dashboard, delay-risk estimates, priority ranking and HPC benchmarking.",
 "System architecture": "Manual entry or CSV → SQLite → Pandas features → Random Forest → priority score → Streamlit pages. HPC benchmark: batches → worker processes → timing.",
 "Technologies": "Python, Streamlit, SQLite, Pandas, Altair, scikit-learn, joblib.",
 "AI methodology": "Features: case type, case age, days since last hearing, adjournments. Missing training numbers are filled with the median. 75/25 stratified train and test split; Random Forest; accuracy, macro precision, macro recall and confusion matrix.",
 "Prioritization method": "Predicted risk plus capped points for adjournments and case age. The weights are project assumptions, not legal criteria.",
 "HPC method": "The same batches run sequentially and through joblib worker processes. Speedup and efficiency come from measured times.",
 "Advantages": "Central records, transparent ranking, repeatable evaluation and measured performance.",
 "Limitations and disclaimer": "Academic project. Synthetic results say nothing about real courts. It makes no legal decisions and cannot determine hearing dates. Cloud file storage is temporary.",
 "Future enhancements": "Real anonymised data, hearing history, user login, a server database and cluster computing.",
}


def about_page(ui):
    ui["page_header"]("ℹ️", "About", "How CourtInsight works.")
    for title, text in ABOUT.items():
        ui["section_title"](title)
        st.write(text)


def build_pages(ui):
    """ui = app.py's globals(), so your existing pages and styling are reused."""
    def dashboard():
        ui["show_dashboard"]()
        ui["section_title"]("AI delay risk (pending cases)")
        df = current()
        warn_demo()
        if df.empty:
            st.info("Add hearing details on the AI Prediction page to see risk counts.")
            return
        for col, level in zip(st.columns(3), LEVELS):
            col.metric(f"{level} risk", int((df.predicted_risk == level).sum()))
        st.bar_chart(df.predicted_risk.value_counts().reindex(LEVELS, fill_value=0))
        if st.session_state["model"][3].startswith("Synthetic"):
            st.caption("From a model trained on synthetic data.")

    return {"🏠  Home": ui["show_home"], "📊  Dashboard": dashboard,
            "🗂️  Update Database": ui["show_update_database"],
            "🔮  AI Prediction": lambda: ai_page(ui), "🎯  Case Prioritization": lambda: priority_page(ui),
            "⚡  HPC Performance": lambda: hpc_page(ui), "ℹ️  About": lambda: about_page(ui)}
