# Build data/eval/hard.jsonl from hand-picked GitHub questions.
# Question text is copied from results/discussion_candidates.json.
# Every gold section key is checked against data/chunks.jsonl before writing.

import json
from pathlib import Path

CANDIDATES = Path("results/discussion_candidates.json")
CHUNKS = Path("data/chunks.jsonl")
OUTPUT = Path("data/eval/hard.jsonl")

# Batch 1 decisions. Facts are drafted from the docs; check them before grading.
ITEMS = [
    {
        "number": 11937,
        "gold_sections": [
            "tutorial/dependencies/dependencies-with-yield.md :: Dependencies with yield > Execution of dependencies with `yield`",
        ],
        "answer_key": [
            "By default, code after yield runs after the response is sent; with scope='function' it runs before the response",
            "The dependency's value is available inside the path operation",
        ],
    },
    {
        "number": 12015,
        "gold_sections": [
            "tutorial/dependencies/dependencies-in-path-operation-decorators.md :: Dependencies in path operation decorators > Add `dependencies` to the *path operation decorator*",
        ],
        "answer_key": [
            "Use the dependencies list in the path operation decorator",
            "Dependency return values are not passed to the path operation function",
        ],
    },
    {
        "number": 12247,
        "gold_sections": [
            "advanced/response-change-status-code.md :: Response - Change Status Code > Use a `Response` parameter",
        ],
        "answer_key": [
            "Declare a Response parameter in the path operation function",
            "Set status_code on that Response object to change the status",
        ],
    },
    {
        "number": 11332,
        "gold_sections": [
            "tutorial/dependencies/sub-dependencies.md :: Sub-dependencies > Using the same dependency multiple times",
        ],
        "answer_key": [
            "Within one request, the dependency's value is cached and reused",
            "Setting use_cache=False makes FastAPI call the dependency again",
        ],
    },
    {
        "number": 11348,
        "gold_sections": [
            "tutorial/handling-errors.md :: Handling Errors > Install custom exception handlers",
        ],
        "answer_key": [
            "Register a handler for an exception class with the @app.exception_handler() decorator",
            "The handler receives the request and the exception and returns a response",
        ],
    },
    {
        "number": 11309,
        "gold_sections": [
            "tutorial/request-files.md :: Request Files > Define `File` Parameters",
        ],
        "answer_key": [
            "Declaring a bytes parameter makes FastAPI read the file and pass its contents as bytes",
            "UploadFile has advantages over bytes, such as a spooled file",
        ],
    },
    {
        "number": 12051,
        "gold_sections": [
            "tutorial/request-files.md :: Request Files > Multiple File Uploads",
        ],
        "answer_key": [
            "Declare a list of UploadFile to accept multiple files",
            "A list of bytes is also possible for multiple files",
        ],
    },
    {
        "number": 11445,
        "gold_sections": [
            "advanced/async-tests.md :: Async Tests > Example",
        ],
        "answer_key": [
            "Async tests use pytest.mark.anyio",
            "Requests are sent with an HTTPX AsyncClient",
        ],
    },
    {
        "number": 11690,
        "gold_sections": [
            "tutorial/dependencies/classes-as-dependencies.md :: Classes as Dependencies > What makes a dependency",
        ],
        "answer_key": [
            "A class can be used as a dependency",
            "FastAPI calls the class to create an instance, which is passed to the path operation function",
        ],
    },
    {
        "number": 12493,
        "gold_sections": [
            "tutorial/cors.md :: CORS (Cross-Origin Resource Sharing) > Use `CORSMiddleware`",
        ],
        "answer_key": [
            "Add CORSMiddleware to the app",
            "allow_origins lists the origins allowed to make cross-origin requests",
        ],
    },
    {
        "number": 11872,
        "gold_sections": [
            "advanced/events.md :: Lifespan Events > Lifespan",
        ],
        "answer_key": [
            "Startup and shutdown code go in a lifespan async context manager",
            "Code after yield runs at shutdown",
        ],
    },
    {
        "number": 11706,
        "gold_sections": [
            "how-to/custom-docs-ui-assets.md :: Custom Docs UI Static Assets (Self-Hosting) > Self-hosting JavaScript and CSS for docs",
        ],
        "answer_key": [
            "Download the Swagger UI files and serve them as static files",
            "The docs UI can load its JavaScript and CSS from files you serve yourself",
        ],
    },
    {
        "number": 15289,
        "gold_sections": [
            "tutorial/query-param-models.md :: Query Parameter Models > Optional Query Parameter Models",
        ],
        "answer_key": [
            "Declare the model parameter with | None and a default of None to make the group optional",
            "If one field is sent, FastAPI requires both fields; a model without a default is still required",
        ],
    },
    {
        "number": 15132,
        "gold_sections": [
            "advanced/behind-a-proxy.md :: Behind a Proxy > Proxy with a stripped path prefix > Providing the `root_path`",
        ],
        "answer_key": [
            "root_path is the ASGI mechanism for a path prefix that a proxy strips",
            "The --root-path command line option provides that root_path",
        ],
    },
        {
        "number": 13973,
        "gold_sections": [
            "tutorial/dependencies/index.md :: Dependencies > To `async` or not to `async`",
        ],
        "answer_key": [
            "Dependencies can be written with async def or def",
            "FastAPI handles sync and async dependencies in either kind of path operation",
        ],
    },
    {
        "number": 11991,
        "gold_sections": [
            "tutorial/dependencies/index.md :: Dependencies > To `async` or not to `async`",
        ],
        "answer_key": [
            "Dependencies can be written with async def or def",
            "FastAPI handles sync and async dependencies in either kind of path operation",
        ],
    },
        {
        "number": 11110,
        "gold_sections": [
            "async.md :: Concurrency and async / await > In a hurry?",
        ],
        "answer_key": [
            "If the library you call doesn't support await, declare the path operation with def, not async def",
            "Use async def only when you use await or don't need to wait on anything",
        ],
    },
	    {
        "number": 11150,
        "gold_sections": [
            "tutorial/bigger-applications.md :: Bigger Applications - Multiple Files > Dependencies",        ],
        "answer_key": [
            "Dependencies can be added to an APIRouter",
            "Dependencies on a router apply to all of its path operations",
        ],
    },
    {
        "number": 11170,
        "gold_sections": [
            "tutorial/schema-extra-example.md :: Declare Request Example Data > `examples` in JSON Schema - OpenAPI > `Body` with multiple `examples`",
        ],
        "answer_key": [
            "Body can take multiple examples",
            "The docs show a Body declaration with more than one named example",
        ],
    },
    {
        "number": 13566,
        "gold_sections": [
            "tutorial/query-param-models.md :: Query Parameter Models > Combine Parameter Models",
        ],
        "answer_key": [
            "More than one query parameter model can be used in a path operation",
            "The fields of each model become query parameters",
        ],
    },
    {
        "number": 13636,
        "gold_sections": [
            "tutorial/dependencies/index.md :: Dependencies > Share `Annotated` dependencies",
        ],
        "answer_key": [
            "Depends goes inside Annotated, which keeps the type information",
            "A type alias can hold Annotated[..., Depends(...)] and be reused",
        ],
    },
    {
        "number": 11987,
        "gold_sections": [
            "advanced/events.md :: Lifespan Events > Use Case",
        ],
        "answer_key": [
            "Lifespan is for loading shared data, such as a machine learning model, once before serving",
            "Loading that data at module top level runs even in simple tests, which is slow",
        ],
    },
    {
        "number": 11265,
        "gold_sections": [
            "advanced/custom-response.md :: Custom Response - HTML, Stream, File, others > JSON Responses",
        ],
        "answer_key": [
            "Using a response model without response_class gives the maximum performance, according to the docs",
            "A response class such as ORJSONResponse can be set for JSON responses",
        ],
    },
    {
        "number": 13621,
        "gold_sections": [
            "async.md :: Concurrency and async / await > Technical Details",
        ],
        "answer_key": [
            "A path operation declared with def runs in an external threadpool",
            "A dependency declared with def also runs in the threadpool",
        ],
    },
    {
        "number": 13484,
        "gold_sections": [
            "advanced/testing-events.md :: Testing Events: lifespan and startup - shutdown",
        ],
        "answer_key": [
            "Use TestClient in a with statement to run the lifespan in tests",
            "The deprecated startup and shutdown events also run when TestClient is used this way",
        ],
    },
    {
        "number": 13261,
        "gold_sections": [
            "advanced/response-directly.md :: Return a Response Directly > How a Response Model Works",
        ],
        "answer_key": [
            "A Response returned directly is not validated against response_model",
            "The response model applies only when FastAPI builds the response",
        ],
    },
    {
        "number": 14151,
        "gold_sections": [
            "tutorial/dependencies/dependencies-with-yield.md :: Dependencies with yield > Early exit and `scope`",
        ],
        "answer_key": [
            "With scope='function', the exit code runs before the response is sent",
            "By default, the exit code runs after the response is sent",
        ],
    },
    {
        "number": 13638,
        "gold_sections": [
            "tutorial/background-tasks.md :: Background Tasks > Using `BackgroundTasks`",
        ],
        "answer_key": [
            "Background tasks run after the response is sent",
            "A task is added with background_tasks.add_task",
        ],
    },
    {
        "number": 13029,
        "gold_sections": [
            "advanced/events.md :: Lifespan Events > Lifespan",
        ],
        "answer_key": [
            "The lifespan can yield a state dictionary",
            "The state is available to requests through request.state",
        ],
    },
    {
        "number": 13243,
        "gold_sections": [
            "tutorial/body-fields.md :: Body - Fields > Import `Field`",
        ],
        "answer_key": [
            "Field adds validation and metadata to model attributes",
            "Field is imported from pydantic",
        ],
    },

]

def main():
    candidates = {r["number"]: r for r in json.loads(CANDIDATES.read_text(encoding="utf-8"))}
    known_keys = {json.loads(line)["section_key"] for line in CHUNKS.read_text(encoding="utf-8").splitlines() if line.strip()}

    rows, problems = [], []
    for index, item in enumerate(ITEMS, start=1):
        number = item["number"]
        if number not in candidates:
            problems.append(f"#{number}: not in candidates file")
            continue
        for key in item["gold_sections"]:
            if key not in known_keys:
                problems.append(f"#{number}: gold key not found in corpus: {key}")
        rows.append({
            "id": f"hard-{index:03d}",
            "question": candidates[number]["question"],
            "gold_sections": item["gold_sections"],
            "answer_key": item["answer_key"],
            "source": candidates[number]["url"],
        })

    if problems:
        print("NOT WRITTEN. Fix these first:")
        for p in problems:
            print("  ", p)
        return

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} questions to {OUTPUT}")


if __name__ == "__main__":
    main()

