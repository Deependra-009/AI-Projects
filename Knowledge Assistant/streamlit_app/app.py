import os
import time
from typing import Any

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://api:8000").rstrip("/")
REQUEST_TIMEOUT = httpx.Timeout(30.0, connect=5.0)

st.set_page_config(page_title="Knowledge Assistant", page_icon="K", layout="wide")
st.markdown(
	"""
	<style>
	@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
	:root { --ink: #182126; --muted: #6d797d; --line: #d9e1df; --coral: #ef735f; }
	html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; color: var(--ink); }
	[data-testid="stAppViewContainer"] { background: #f4f7f5; }
	[data-testid="stSidebar"] { background: #182126; }
	[data-testid="stSidebar"] * { color: #edf5f1; }
	.brand { padding: 1.5rem 0 1rem; border-bottom: 1px solid #314047; }
	.brand-mark { display: inline-flex; width: 2rem; height: 2rem; align-items: center; justify-content: center;
		background: var(--coral); color: white; font-weight: 700; margin-right: .55rem; }
	.eyebrow { color: var(--coral); font: 500 .72rem 'DM Mono', monospace; letter-spacing: .08em; text-transform: uppercase; }
	h1 { font-size: 2.5rem !important; margin-bottom: .2rem !important; }
	.subtitle { color: var(--muted); font-size: 1rem; margin-bottom: 1.5rem; }
	.metric { background: white; border: 1px solid var(--line); padding: 1rem 1.1rem; min-height: 6rem; }
	.metric-label { color: var(--muted); font: .68rem 'DM Mono', monospace; text-transform: uppercase; }
	.metric-value { font-size: 1.6rem; font-weight: 600; margin-top: .45rem; }
	.result-meta { color: var(--muted); font: .7rem 'DM Mono', monospace; text-transform: uppercase; }
	.result-content { font-size: .98rem; line-height: 1.6; margin-top: .5rem; }
	.stButton > button { border-radius: 2px; border: 1px solid var(--ink); }
	.stButton > button[kind="primary"] { background: var(--coral); border-color: var(--coral); }
	</style>
	""",
	unsafe_allow_html=True,
)


def api_request(method: str, path: str, **kwargs: Any) -> httpx.Response | None:
	try:
		with httpx.Client(base_url=API_URL, timeout=REQUEST_TIMEOUT) as client:
			response = client.request(method, path, **kwargs)
		response.raise_for_status()
		return response
	except httpx.HTTPStatusError as error:
		st.error(f"Backend error ({error.response.status_code}): {error.response.text[:300]}")
	except httpx.HTTPError as error:
		st.error(f"Cannot reach the backend at {API_URL}: {error}")
	return None


def load_documents() -> list[dict[str, Any]]:
	response = api_request("GET", "/api/v1/documents")
	return response.json() if response is not None else []


def status_label(value: str) -> str:
	return value.replace("_", " ").title()


def show_ingestion_status(job_id: str) -> None:
	st.markdown("### Ingestion status")
	status_area = st.empty()
	for attempt in range(30):
		job_response = api_request("GET", f"/api/v1/ingestion/jobs/{job_id}")
		if job_response is None:
			return
		job = job_response.json()
		with status_area.container():
			st.progress(job["progress"], text=f"{status_label(job['stage'])} · {job['progress']}%")
			if job.get("error_message"):
				st.error(job["error_message"])
			elif job["stage"] == "COMPLETED":
				st.success("Document is ready for search.")
			elif attempt == 29:
				st.info("Processing is still running. Return to Ingest to check again.")
			else:
				st.caption("Backend processing is running...")
		if job["stage"] in {"COMPLETED", "FAILED", "CANCELLED"}:
			return
		time.sleep(2)


with st.sidebar:
	st.markdown(
		'<div class="brand"><span class="brand-mark">K</span><strong>Knowledge<br>Assistant</strong></div>',
		unsafe_allow_html=True,
	)
	st.markdown("<div style='height: 1.2rem'></div>", unsafe_allow_html=True)
	st.caption("Engineering document intelligence")
	st.divider()
	st.markdown("**Workspace**")
	active_view = st.radio("Navigation", ["Search", "Documents", "Ingest"], label_visibility="collapsed")
	st.divider()
	health_response = api_request("GET", "/api/v1/health/ready")
	if health_response is not None:
		health = health_response.json()
		st.success("Backend ready")
		st.caption(f"Database: {health['checks'].get('database', 'unknown')}")
		st.caption(f"Redis: {health['checks'].get('redis', 'unknown')}")

documents = load_documents()

if active_view == "Search":
	st.markdown('<div class="eyebrow">Retrieval workspace</div>', unsafe_allow_html=True)
	st.title("Find the signal in your knowledge base")
	st.markdown('<div class="subtitle">Search indexed engineering documents with semantic, lexical, or hybrid retrieval.</div>', unsafe_allow_html=True)
	total = len(documents)
	ready = sum(document.get("status") == "READY" for document in documents)
	metric_one, metric_two, metric_three = st.columns(3)
	with metric_one:
		st.markdown(f'<div class="metric"><div class="metric-label">Documents</div><div class="metric-value">{total}</div></div>', unsafe_allow_html=True)
	with metric_two:
		st.markdown(f'<div class="metric"><div class="metric-label">Ready to search</div><div class="metric-value">{ready}</div></div>', unsafe_allow_html=True)
	with metric_three:
		st.markdown('<div class="metric"><div class="metric-label">Search index</div><div class="metric-value">pgvector</div></div>', unsafe_allow_html=True)

	st.markdown("### Ask your workspace")
	with st.form("search_form"):
		query = st.text_input("Question or exact phrase", placeholder="How is authentication implemented?")
		controls = st.columns([1, 1, 1, 2])
		with controls[0]:
			mode = st.selectbox("Mode", ["hybrid", "semantic", "keyword"])
		with controls[1]:
			top_k = st.slider("Results", min_value=1, max_value=20, value=8)
		with controls[2]:
			projects = sorted({document["project"] for document in documents if document.get("project")})
			project = st.selectbox("Project", ["All projects", *projects])
		with controls[3]:
			st.markdown("<div style='height: 1.65rem'></div>", unsafe_allow_html=True)
			submitted = st.form_submit_button("Search knowledge base", type="primary", use_container_width=True)

	if submitted:
		if not query.strip():
			st.warning("Enter a question or phrase to search.")
		else:
			payload = {"query": query.strip(), "search_mode": mode, "top_k": top_k}
			if project != "All projects":
				payload["project"] = project
			response = api_request("POST", "/api/v1/search", json=payload)
			if response is not None:
				st.session_state["last_query"] = query.strip()
				st.session_state["last_results"] = response.json().get("results", [])

	results = st.session_state.get("last_results", [])
	if results:
		st.markdown(f"### {len(results)} results for `{st.session_state.get('last_query', '')}`")
		for index, result in enumerate(results, start=1):
			with st.expander(f"{index:02d}  {result['document_name']}", expanded=index == 1):
				page = f" &nbsp; | &nbsp; page {result['page']}" if result.get("page") else ""
				st.markdown(
					f"<div class='result-meta'>{result['retrieval_method']} &nbsp; | &nbsp; score {result['score']:.4f}"
					f" &nbsp; | &nbsp; {result.get('section') or 'unsectioned'}{page}</div>",
					unsafe_allow_html=True,
				)
				st.markdown(f"<div class='result-content'>{result['content']}</div>", unsafe_allow_html=True)
	elif st.session_state.get("last_query"):
		st.info("No indexed chunks matched that query. Upload a document or try a broader phrase.")

elif active_view == "Documents":
	st.markdown('<div class="eyebrow">Knowledge library</div>', unsafe_allow_html=True)
	st.title("Documents")
	st.markdown('<div class="subtitle">Review the sources available to the retrieval pipeline.</div>', unsafe_allow_html=True)
	if st.button("Refresh library"):
		st.rerun()
	if not documents:
		st.info("No documents have been uploaded yet. Use Ingest to add the first source.")
	for document in documents:
		with st.container(border=True):
			columns = st.columns([3, 1, 1])
			with columns[0]:
				st.subheader(document["title"])
				st.caption(f"{document['source_filename']}  |  {document.get('project') or 'No project'}")
				if document.get("description"):
					st.write(document["description"])
			with columns[1]:
				st.metric("Status", status_label(document["status"]))
			with columns[2]:
				st.caption("Tags")
				st.write(", ".join(document.get("tags", [])) or "None")
				if st.button("Delete", key=f"delete_{document['id']}", type="secondary"):
					response = api_request("DELETE", f"/api/v1/documents/{document['id']}")
					if response is not None:
						st.success("Document deleted.")
						st.rerun()

else:
	st.markdown('<div class="eyebrow">Ingestion desk</div>', unsafe_allow_html=True)
	st.title("Add a knowledge source")
	st.markdown('<div class="subtitle">Upload a supported document and follow its indexing progress.</div>', unsafe_allow_html=True)
	with st.form("upload_form"):
		uploaded_file = st.file_uploader("Document", type=["pdf", "docx", "txt", "md", "markdown", "html", "csv", "json"])
		title = st.text_input("Title", placeholder="Architecture decision record")
		details = st.columns(2)
		with details[0]:
			project = st.text_input("Project", placeholder="platform")
		with details[1]:
			tags = st.text_input("Tags", placeholder="api, security, python")
		description = st.text_area("Description", height=90)
		upload_submitted = st.form_submit_button("Upload and index", type="primary")

	if upload_submitted:
		if uploaded_file is None:
			st.warning("Choose a document first.")
		else:
			form_data = {"title": title, "description": description, "project": project, "tags": tags}
			files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type or "application/octet-stream")}
			response = api_request("POST", "/api/v1/documents", data=form_data, files=files)
			if response is not None:
				job = response.json()
				st.session_state["job_id"] = job["id"]
				st.success(f"Upload accepted. Job: {job['id']}")

	job_id = st.session_state.get("job_id")
	if job_id:
		show_ingestion_status(job_id)
