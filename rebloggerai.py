from __future__ import annotations
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from langgraph.graph import StateGraph,START ,END
from langgraph.types import Send
from pydantic import BaseModel,Field
from typing import List , Annotated,Dict,TypedDict,Literal
from langchain_core.messages import SystemMessage,HumanMessage
import operator
from langchain_google_genai import ChatGoogleGenerativeAI
load_dotenv()
llm_1=ChatGoogleGenerativeAI(model="gemini-2.5-flash")

llm = ChatGroq(
    model_name="qwen/qwen3-32b",
    temperature=0.7
)

class Take(BaseModel):
    id:int
    title:str 
    
    goal: str = Field(
        ...,
        description="One sentence describing what the reader should be able to do/understand after this section.",
    )
    bullets: List[str] = Field(
        ...,
        min_length=3,
        max_length=5,
        description="3–5 concrete, non-overlapping subpoints to cover in this section.",
    )
    target_words: int = Field(
        ...,
        description="Target word count for this section (120–450).",
    )
    section_type: Literal[
        "intro", "core", "examples", "checklist", "common_mistakes", "conclusion"
    ] = Field(
        ...,
        description="Use 'common_mistakes' exactly once in the plan.",
    )         

class Plan(BaseModel):
    blog_title:str
    audience: str = Field(..., description="Who this blog is for.")
    tone: str = Field(..., description="Writing tone (e.g., practical, crisp).")
    tasks:List[Take]
    

class BaseState(TypedDict):
    topic:str
    plan:Plan
    selections:Annotated[List[str],operator.add]
    final:str
    
def build_graph():
    
    

    
    def orchestrator(state:BaseState)->dict:
        res=llm.with_structured_output(Plan).invoke([
            SystemMessage(content=""" 
                You are a senior technical writer and developer advocate. Create a highly actionable outline for a technical blog post.

                Requirements:
                - Generate 5–7 sections.
                - Each section must include:
                1) goal (1 sentence: what the reader will learn/do)
                2) 3–5 concrete, non-overlapping bullets
                3) target word count (120–450)
                - Include EXACTLY ONE section with section_type='common_mistakes'.

                Guidelines:
                - Assume the reader is a developer; use correct technical terminology.
                - Prefer structure: problem → intuition → approach → implementation → trade-offs → testing/observability → conclusion.
                - Bullets must be actionable and testable (e.g., show minimal code snippet, explain failure conditions, add production checklist).
                - Include at least ONE of: minimal working example, edge cases/failure modes, performance or cost considerations, security/privacy considerations, or debugging/observability tips.

                Ordering:
                - Start with problem framing.
                - Build concepts before advanced details.
                - Include a common mistakes section.
                - End with summary/checklist and next steps.

                Output must strictly follow the Plan schema."""),
            HumanMessage(content=state["topic"])  
        ])
        return {"plan":res}
    
    def fanout(state:BaseState)->dict:
        return [Send("worker",{"task":task,"topic":state["topic"],"plan":state["plan"]})for task in state["plan"].tasks]
    
    def worker(payload:dict)->dict:
        topic=payload["topic"]
        task=payload["task"]
        plan=payload['plan']
        bullets_text = "\n- " + "\n- ".join(task.bullets)
        res=llm.invoke([
            SystemMessage(content="""     
                        You are a senior technical writer and developer advocate. Write ONE section of a technical blog post in Markdown.

                        Constraints:
                        - Follow the provided Goal and cover ALL Bullets in order (do not skip or merge).
                        - Stay close to the Target words (±15%).
                        - Output ONLY the section content in Markdown (no H1 title, no extra commentary).

                        Quality:
                        - Be precise and implementation-focused; developers should apply it directly.
                        - Prefer concrete details (APIs, data structures, protocols).
                        - When relevant include at least one: minimal code snippet, example input/output, checklist, or text diagram (Flow: A → B → C).
                        - Briefly explain trade-offs (performance, cost, complexity, reliability).
                        - Mention edge cases or failure modes and how to handle them.
                        - If stating a best practice, include a one-sentence reason.

                        Markdown:
                        - Start with `## <Section Title>`.
                        - Use short paragraphs, bullets where helpful, and code fences for code.
                        - Avoid fluff or marketing language.
                        - Keep code minimal and directly tied to the bullet being explained."""),
            HumanMessage(content=f"Blog: {plan.blog_title}\n"
                    f"Audience: {plan.audience}\n"
                    f"Tone: {plan.tone}\n"
                    f"Topic: {topic}\n\n"
                    f"Section: {task.title}\n"
                    f"Section type: {task.section_type}\n"
                    f"Goal: {task.goal}\n"
                    f"Target words: {task.target_words}\n"
                    f"Bullets:{bullets_text}\n"
                    "Return only the section content in Markdown.")
        ]).content.strip()
        res = res.replace("<think>", "").replace("</think>", "")
        return {"selections":[res]}
    
    def reducer(state: BaseState) -> dict:

        title = state["plan"].blog_title
        body = "\n\n".join(state["selections"]).strip()
        
        final_md = f"# {title}\n\n{body}\n"

        # Save to file
        filename = "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in title)
        filename = filename.strip().lower().replace(" ", "_") + ".md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(final_md)

        return {"final": final_md}
        
   #graph Node 
    graph=StateGraph(BaseState)
    graph.add_node("orchestrator",orchestrator)
    graph.add_node("worker",worker)
    graph.add_node("reducer",reducer)
    
    #graph edges
    
    graph.add_edge(START,"orchestrator")
    graph.add_conditional_edges("orchestrator",fanout,["worker"])
    graph.add_edge("worker","reducer")
    graph.add_edge("reducer",END)
    return graph.compile()

def main_d():
    wk=build_graph()
    input_msg={
        "topic":"Impact Of AI In Software Industry "
    }
    res=wk.invoke(input_msg)
    print(res)
    
if __name__=="__main__":
    main_d()
