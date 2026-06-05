import time
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from langchain_google_genai import ChatGoogleGenerativeAI
from config import MODEL_ID, API_KEY, console

llm = ChatGoogleGenerativeAI(model=MODEL_ID, temperature=0.0, google_api_key=API_KEY)

LAST_CALL_TIME = 0
MIN_INTERVAL = 4.01  

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception),
    before_sleep=lambda retry_state: console.print(f"[yellow]API call failed, retrying... (attempt {retry_state.attempt_number})[/yellow]")
)
async def invoke_llm(llm_with_tools, messages):
    global LAST_CALL_TIME
    elapsed = time.time() - LAST_CALL_TIME
    if elapsed < MIN_INTERVAL:
        await asyncio.sleep(MIN_INTERVAL - elapsed)
    
    result = await llm_with_tools.ainvoke(messages)
    LAST_CALL_TIME = time.time()
    return result
