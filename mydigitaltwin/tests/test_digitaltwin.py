import json
import os
import sqlite3
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

PROJECT = "mydigitaltwin"


# ======================= database.py =======================

@pytest.fixture
def database(load_module, tmp_path, monkeypatch):
    module = load_module(PROJECT, "database")
    monkeypatch.setattr(module, "SQL_DB_FILE", str(tmp_path / "test_logs.db"))
    module.init_sql_db()
    return module


def _rows(database, sql):
    conn = sqlite3.connect(database.SQL_DB_FILE)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_default_db_path_is_next_to_the_script(load_module):
    module = load_module(PROJECT, "database")
    assert os.path.dirname(module.SQL_DB_FILE) == os.path.dirname(os.path.abspath(module.__file__))


def test_init_is_idempotent(database):
    database.init_sql_db()
    tables = {r[0] for r in _rows(database, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"logs", "contact_requests"} <= tables


@pytest.mark.parametrize("value, expected", [
    ("  hello  ", "hello"),
    ("a\x00b", "ab"),
    (None, ""),
    (123, ""),
])
def test_sanitize_input(database, value, expected):
    assert database.sanitize_input(value) == expected


def test_sanitize_input_truncates(database):
    assert database.sanitize_input("x" * 50, max_length=10) == "x" * 10


def test_log_conversation_stores_sanitized_text(database):
    database.log_conversation("q\x00?", "a" * 5000)
    [(question, answer)] = _rows(database, "SELECT user_question, bot_answer FROM logs")
    assert question == "q?"
    assert len(answer) == 4000


def test_log_conversation_treats_sql_as_plain_text(database):
    payload = "x'); DROP TABLE logs; --"
    database.log_conversation(payload, "ok")
    assert _rows(database, "SELECT user_question FROM logs") == [(payload,)]


def test_log_contact_request(database):
    result = database.log_contact_request("Ada\x00", "ada@example.com", "Let's talk")
    assert result == "Success: Contact request for Ada has been securely logged."
    assert _rows(database, "SELECT name, email, message FROM contact_requests") == [
        ("Ada", "ada@example.com", "Let's talk")
    ]


class _FailingConnection:
    """Connection whose execute fails, recording whether close() was still called."""

    def __init__(self):
        self.closed = False
        self.rolled_back = False

    def execute(self, *args):
        raise sqlite3.OperationalError("disk I/O error")

    def cursor(self):
        return self

    def commit(self):
        pass

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.rollback()
        return False


@pytest.mark.parametrize("call", [
    lambda db: db.init_sql_db(),
    lambda db: db.log_conversation("q", "a"),
    lambda db: db.log_contact_request("n", "e", "m"),
])
def test_connection_closed_even_when_query_fails(database, monkeypatch, call):
    conn = _FailingConnection()
    monkeypatch.setattr(database.sqlite3, "connect", lambda *_: conn)

    with pytest.raises(sqlite3.OperationalError):
        call(database)
    assert conn.closed
    assert conn.rolled_back


# ======================= rag_engine.py =======================

@pytest.fixture
def rag_module(load_module):
    return load_module(PROJECT, "rag_engine", {
        "pypdf": {"PdfReader": MagicMock()},
        "chromadb": {"PersistentClient": MagicMock()},
        "chromadb.utils": {"embedding_functions": MagicMock()},
    })


@pytest.fixture
def rag(rag_module):
    return rag_module.RAGEngine(api_key="test-key", db_path="unused")


def _words(n):
    return " ".join(f"w{i}" for i in range(n))


def test_chunk_empty_text(rag):
    assert rag._chunk_text("") == []


def test_chunk_short_text_is_single_chunk(rag):
    assert rag._chunk_text(_words(10)) == [_words(10)]


def test_chunk_exact_size_is_single_chunk(rag):
    assert rag._chunk_text(_words(100)) == [_words(100)]


def test_chunks_overlap_and_cover_all_words(rag):
    chunks = rag._chunk_text(_words(250), chunk_size=100, overlap=30)
    split = [c.split() for c in chunks]

    assert [len(c) for c in split] == [100, 100, 100, 40]
    assert split[0][-30:] == split[1][:30]
    covered = {w for c in split for w in c}
    assert covered == set(_words(250).split())


def test_no_tail_chunk_is_subset_of_previous(rag):
    chunks = [set(c.split()) for c in rag._chunk_text(_words(240), chunk_size=100, overlap=30)]
    for prev, cur in zip(chunks, chunks[1:]):
        assert not cur <= prev


@pytest.mark.parametrize("chunk_size, overlap", [(100, 100), (100, 150), (0, 0), (10, -1)])
def test_chunk_rejects_invalid_parameters(rag, chunk_size, overlap):
    with pytest.raises(ValueError):
        rag._chunk_text(_words(10), chunk_size=chunk_size, overlap=overlap)


def test_default_db_path_is_next_to_the_script(rag_module):
    rag_module.chromadb.PersistentClient.reset_mock()
    rag_module.RAGEngine(api_key="k")
    path = rag_module.chromadb.PersistentClient.call_args.kwargs["path"]
    assert path == os.path.join(os.path.dirname(os.path.abspath(rag_module.__file__)), "chroma_db")


@pytest.mark.parametrize("query_result", [{"documents": []}, {"documents": [[]]}, {}])
def test_retrieve_context_empty_results(rag, query_result):
    rag.chroma_client.get_or_create_collection.return_value.query.return_value = query_result
    assert rag.retrieve_context("anything") == ""


def test_retrieve_context_joins_documents(rag):
    rag.chroma_client.get_or_create_collection.return_value.query.return_value = {"documents": [["a", "b"]]}
    assert rag.retrieve_context("skills", n_results=2) == "a\n\nb"
    rag.chroma_client.get_or_create_collection.return_value.query.assert_called_once_with(
        query_texts=["skills"], n_results=2
    )


def test_index_pdf_handles_pages_without_text(rag, rag_module, tmp_path, monkeypatch):
    pdf = tmp_path / "cv.pdf"
    pdf.write_bytes(b"%PDF-stub")
    pages = [SimpleNamespace(extract_text=lambda: "hello world"), SimpleNamespace(extract_text=lambda: None)]
    monkeypatch.setattr(rag_module, "PdfReader", lambda path: SimpleNamespace(pages=pages))
    rag.chroma_client.list_collections.return_value = []
    collection = rag.chroma_client.get_or_create_collection.return_value

    rag.index_pdf(str(pdf))

    collection.add.assert_called_once_with(
        documents=["hello world"], ids=["chunk_0"], metadatas=[{"source": str(pdf)}]
    )


def test_index_pdf_missing_file_is_noop(rag):
    rag.index_pdf("does-not-exist.pdf")
    rag.chroma_client.get_or_create_collection.assert_not_called()


# ======================= app.py =======================

@pytest.fixture
def twin(load_module):
    client = MagicMock()
    database_stub = {
        "init_sql_db": MagicMock(),
        "log_conversation": MagicMock(),
        "log_contact_request": MagicMock(return_value="Success: logged"),
    }
    module = load_module(PROJECT, "app", {
        "gradio": MagicMock(),
        "openai": {"OpenAI": MagicMock(return_value=client)},
        "rag_engine": {"RAGEngine": MagicMock()},
        "database": database_stub,
        "dotenv": {"load_dotenv": lambda **kwargs: None},
    })
    return module, client


def _completion(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    finish = "tool_calls" if tool_calls else "stop"
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish, message=message)])


def _tool_call(name, args, call_id="call_1"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=json.dumps(args)))


USER_HISTORY = [{"role": "user", "content": "What did you build?", "metadata": {"ignored": True}}]


def test_startup_indexes_pdf_from_script_directory(twin):
    module, _ = twin
    module.rag.index_pdf.assert_called_once_with(module.PDF_PATH)
    assert os.path.dirname(module.PDF_PATH) == os.path.dirname(os.path.abspath(module.__file__))


def test_chat_plain_answer(twin):
    module, client = twin
    client.chat.completions.create.return_value = _completion("I built agents.")

    history = module.chat(list(USER_HISTORY))

    assert history[-1] == {"role": "assistant", "content": "I built agents."}
    assert history[0] == {"role": "user", "content": "What did you build?"}
    module.log_conversation.assert_called_once_with("What did you build?", "I built agents.")


def test_chat_runs_tool_then_answers_with_same_temperature(twin):
    module, client = twin
    module.rag.retrieve_context.return_value = "resume snippet"
    client.chat.completions.create.side_effect = [
        _completion(tool_calls=[_tool_call("query_resume", {"query": "projects"})]),
        _completion("Here are my projects."),
    ]

    history = module.chat(list(USER_HISTORY))

    assert history[-1]["content"] == "Here are my projects."
    module.rag.retrieve_context.assert_called_once_with(query="projects")
    calls = client.chat.completions.create.call_args_list
    assert all(c.kwargs["temperature"] == module.TEMPERATURE for c in calls)
    assert all(c.kwargs["model"] == module.MODEL for c in calls)
    tool_message = calls[1].kwargs["messages"][-1]
    assert tool_message == {"tool_call_id": "call_1", "role": "tool", "name": "query_resume", "content": "resume snippet"}


def test_chat_stops_after_max_tool_rounds(twin):
    module, client = twin
    module.rag.retrieve_context.return_value = "ctx"
    client.chat.completions.create.return_value = _completion(
        tool_calls=[_tool_call("query_resume", {"query": "again"})]
    )

    history = module.chat(list(USER_HISTORY))

    assert client.chat.completions.create.call_count == module.MAX_TOOL_ROUNDS + 1
    assert history[-1]["role"] == "assistant"
    assert "Exceeded" in history[-1]["content"]


def test_chat_error_is_shown_in_ui_and_logged(twin):
    module, client = twin
    client.chat.completions.create.side_effect = RuntimeError("rate limited")

    history = module.chat(list(USER_HISTORY))

    assert history[-1] == {"role": "assistant", "content": "An agent routing error occurred: rate limited"}
    module.log_conversation.assert_called_once_with("What did you build?", history[-1]["content"])


def test_handle_tool_calls_saves_contact(twin):
    module, _ = twin
    message = SimpleNamespace(tool_calls=[
        _tool_call("save_contact_info", {"name": "Ada", "email": "ada@example.com", "message": "Hi"}, "c9")
    ])

    [result] = module.handle_tool_calls(message)

    module.log_contact_request.assert_called_once_with(name="Ada", email="ada@example.com", message="Hi")
    assert result["tool_call_id"] == "c9" and result["content"] == "Success: logged"


def test_handle_tool_calls_unknown_tool(twin):
    module, _ = twin
    message = SimpleNamespace(tool_calls=[_tool_call("delete_everything", {})])

    [result] = module.handle_tool_calls(message)

    assert result["content"] == "Error: Tool not found."


def test_put_message_in_chatbot(twin):
    module, _ = twin
    assert module.put_message_in_chatbot("hi", []) == ("", [{"role": "user", "content": "hi"}])


def test_tool_schemas_match_handler(load_module):
    helpers = load_module(PROJECT, "helpers")
    names = {t["function"]["name"] for t in helpers.tools}
    assert names == {"query_resume", "save_contact_info"}
