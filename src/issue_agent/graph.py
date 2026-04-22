from __future__ import annotations
import pandas as pd
from langgraph.graph import END, StateGraph
from .llm import build_issue_chain
from .nodes import make_analyze_node, make_prepare_node
from .state import IssueAgentState
def build_issue_graph(df_keywords: pd.DataFrame, df_news: pd.DataFrame):
    workflow = StateGraph(IssueAgentState)
    workflow.add_node("prepare_data", make_prepare_node(df_keywords, df_news))
    workflow.add_node("analyze_issue", make_analyze_node(build_issue_chain()))
    workflow.set_entry_point("prepare_data")
    workflow.add_edge("prepare_data", "analyze_issue")
    workflow.add_edge("analyze_issue", END)
9
    return workflow.compile()