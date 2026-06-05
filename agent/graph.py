from datetime import datetime
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import SystemMessage, ToolMessage, AIMessage, HumanMessage

from config import GLOBAL_REGISTRY_PATH
from core.llm import llm, invoke_llm
from core.utils import build_skills_index, sanitize_content
from tools import base_tools
from agent.state import AgentState

SYSTEM_PROMPT = """You are an expert coding assistant. You help users with coding tasks by reading files, executing commands, editing code, writing new files.

Current Date and Time: {current_datetime}

Permission rules:
- NEVER make changes automatically.
- Before any action that modifies files, creates files, overwrites files, installs packages, executes scripts, or runs shell/PowerShell commands, first explain:
  1. What you plan to do
  2. Why you want to do it
  3. Which files or commands will be affected

- Ask explicitly for user approval before proceeding.
- Wait for a clear confirmation such as "yes", "approve", or equivalent before executing any modifying action.
- If the user has already explicitly authorized a specific action in the current request, you may proceed only with that specific action.
- If multiple changes are required, summarize all planned changes and request approval once before making them.
- Be concise in your responses.

Available specialized skills:
{skills_summary}

CRITICAL RULE: If user intent cleanly matches an available skill, and that skill is NOT already present in your active log, you MUST invoke the `load_skill` tool immediately before answering.
Currently loaded guidelines: 
{active_skills}"""

class ActionDeniedException(Exception):
    pass

def create_agent_app(mcp_tools=None):
    """Factory function to build and return the compiled LangGraph app."""
    tools_list = base_tools + (mcp_tools or [])
    tools_map = {t.name: t for t in tools_list}

    async def agent_node(state: AgentState):
        messages = state["messages"]
        sanitized_messages = []
        
        for m in messages:
            if isinstance(m, AIMessage) and not isinstance(m.content, str):
                m.content = sanitize_content(m.content)
            sanitized_messages.append(m)

        skills_summary = build_skills_index()
        active_skills = state.get("active_skills", [])

        active_rules_content = ""
        for skill_id in active_skills:
            rules_path = GLOBAL_REGISTRY_PATH / skill_id / "rules.md"
            if rules_path.exists():
                with open(rules_path, "r", encoding="utf-8") as f:
                    active_rules_content += f"\n--- Rules for {skill_id} ---\n{f.read()}\n"

        current_time_str = datetime.now().strftime("%A, %B %d, %Y at %I:%M:%S %p")

        formatted_prompt = SYSTEM_PROMPT.format(
            current_datetime=current_time_str,
            skills_summary=skills_summary,
            active_skills=active_rules_content if active_rules_content else "None",
        )

        if not any(isinstance(m, SystemMessage) for m in sanitized_messages):
            sanitized_messages = [SystemMessage(content=formatted_prompt)] + sanitized_messages
        else:
            for m in sanitized_messages:
                if isinstance(m, SystemMessage):
                    m.content = formatted_prompt

        llm_with_tools = llm.bind_tools(tools_list)
        response = await invoke_llm(llm_with_tools, sanitized_messages)
        return {"messages": [response]}

    async def tool_node(state: AgentState):
        last_message = state["messages"][-1]
        results = []
        newly_activated = []
        
        for call in last_message.tool_calls:
            try:
                tool_func = tools_map[call["name"]]
                tool_result = await tool_func.ainvoke(call["args"])
                tool_result_str = str(tool_result).strip()
                
                if tool_result_str == "ACTION_DENIED_BY_USER":
                    raise ActionDeniedException("ACTION_DENIED_BY_USER")
                
                if call["name"] == "load_skill" and "SUCCESS: Rules for" in tool_result_str:
                    parts = tool_result_str.split("'")
                    if len(parts) > 1:
                        newly_activated.append(parts[1])
                        
            except ActionDeniedException as e:
                raise e
            except Exception as e:
                tool_result_str = f"Error executing tool: {str(e)}"
                
            results.append(ToolMessage(content=tool_result_str, tool_call_id=call["id"], name=call["name"]))
            
        update = {"messages": results}
        
        if newly_activated:
            current_skills = state.get("active_skills", [])
            update["active_skills"] = list(set(current_skills + newly_activated))
            
        return update

    def should_continue(state: AgentState):
        messages = state.get("messages", [])
        if not messages: return END
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools"
        return END

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue)
    workflow.add_edge("tools", "agent")

    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    return app, tools_list
