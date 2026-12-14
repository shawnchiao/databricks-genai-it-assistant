"""Deployable IT assistant: native Databricks tools + MLflow ResponsesAgent."""
import mlflow
from databricks_langchain import ChatDatabricks, UCFunctionToolkit, VectorSearchRetrieverTool
from unitycatalog.ai.core.databricks import DatabricksFunctionClient
from langchain.agents import create_agent
from mlflow.pyfunc import ResponsesAgent
from mlflow.types.responses import (
    ResponsesAgentRequest, ResponsesAgentResponse,
    output_to_responses_items_stream, to_chat_completions_input,
)

MODEL = "databricks-gpt-oss-20b"
UC_FUNCTION = "it_assistant.demo.get_ticket"
VECTOR_INDEX = "it_assistant.demo.documents_index"

uc_client = DatabricksFunctionClient()
toolkit = UCFunctionToolkit(function_names=[UC_FUNCTION], client=uc_client)
search_tool = VectorSearchRetrieverTool(
    index_name=VECTOR_INDEX,
    tool_name="search_documents",
    tool_description="Search internal IT guides and troubleshooting documents.",
    columns=["chunk_id", "source", "content"],
    num_results=3,
)

tools = [*toolkit.tools, search_tool]
model = ChatDatabricks(endpoint=MODEL)
agent = create_agent(
    model=model,
    tools=tools,
    system_prompt="""
        You are an IT support assistant.
        Always use the ticket lookup tool for ticket enquiries.
        Always search documents for internal IT procedures.
        Never invent ticket information.
        If a ticket does not exist, explicitly say it was not found.
        Keep answers concise and cite document sources.
    """,
)

class ITAssistantAgent(ResponsesAgent):
    def predict(self, request: ResponsesAgentRequest) -> ResponsesAgentResponse:
        outputs = [event.item for event in self.predict_stream(request)
                   if event.type == "response.output_item.done"]
        return ResponsesAgentResponse(output=outputs)

    def predict_stream(self, request: ResponsesAgentRequest):
        messages = to_chat_completions_input([item.model_dump() for item in request.input])
        for step in agent.stream({"messages": messages}, stream_mode="updates"):
            for node_data in step.values():
                if node_data and node_data.get("messages"):
                    yield from output_to_responses_items_stream(node_data["messages"])

mlflow.langchain.autolog()
AGENT = ITAssistantAgent()
mlflow.models.set_model(AGENT)
