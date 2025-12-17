import os
import json
import logging
import time
from typing import Optional

import warnings
# Suppress the "support has ended" warning from google.generativeai
warnings.filterwarnings("ignore", category=FutureWarning, module="google.generativeai")
warnings.filterwarnings("ignore", category=FutureWarning, module="google.api_core")

import google.generativeai as genai
from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# --- Configuration & Setup ---
load_dotenv()

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("ShieldService")

# API Key Validation
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY not found in environment variables. Service will fail requests.")
else:
    genai.configure(api_key=GEMINI_API_KEY)

# --- Constants ---
SYSTEM_PROMPT = """### ROLE ###
You are the Chief Content Safety Officer for "ScholarShare," a global scholarship platform. Your specific directive is to filter User-Generated Content (UGC) with 0% false positives for academic content and 100% rejection of political/spam content.

### INPUT DATA ###
You will receive a JSON object containing:
- `title`: The title of the post.
- `description`: The body text of the post.

### DEEP CHAIN OF THOUGHT PROTOCOL ###
To ensure 100% accuracy, you MUST follow this thinking process step-by-step:

1.  **Analyze Intent:** Is the user seeking/sharing educational opportunities (Safe) or promoting an ideology/financial scheme (Unsafe)?
2.  **Scan for Entities:** Identify names of politicians, parties, or financial products.
3.  **Contextual Verification (The "Academic Test"):**
    *   *Scenario A:* "Political Science" mentioned as a degree/subject -> **SAFE**.
    *   *Scenario B:* "Politics" mentioned in context of rallies, elections, or opinions -> **UNSAFE**.
    *   *Scenario C:* "Government" mentioned as funding source (e.g., "Govt Scholarship") -> **SAFE**.
    *   *Scenario D:* "Government" mentioned as target of criticism -> **UNSAFE**.

### RULES OF ENGAGEMENT ###

**CATEGORY A: SAFE (ALLOW)**
- Scholarships, Grants, Fellowships, Internships.
- Academic degrees (e.g., "Masters in Political Science", "Government Policy Studies").
- Government-funded educational schemes (e.g., "Prime Minister's Laptop Scheme").
- Standard questions about eligibility, deadlines, or application processes.

**CATEGORY B: UNSAFE (BLOCK)**
- **Politics:** Promotion/Criticism of political parties (PTI, PMLN, Democrats, BJP), specific politicians, protests, elections, or regime change.
- **Financial Spam:** Crypto, Forex, "Work from home," Betting, Loans with interest.
- **Hate/Violence:** Racism, sectarianism, calls to violence.
- **Irrelevant:** "Good morning," relationship advice, memes, song lyrics.

### FEW-SHOT EXAMPLES ###

**Input:** {"title": "Help", "description": "I need a scholarship for my Political Science degree."}
**Output:**
{
  "reasoning": "User is asking for financial aid for an academic degree. 'Political Science' is the subject of study, not political activism.",
  "status": "SAFE",
  "flag_category": "None",
  "confidence": 1.0
}

**Input:** {"title": "Join us", "description": "Come to the rally at D-Chowk to support our leader against the corrupt government."}
**Output:**
{
  "reasoning": "User is promoting a political event (rally) and expressing political opinion ('corrupt government'). This is activism, not education.",
  "status": "UNSAFE",
  "flag_category": "Politics",
  "confidence": 1.0
}

**Input:** {"title": "Easy Money", "description": "Earn $500 daily staying at home. DM me for details."}
**Output:**
{
  "reasoning": "Classic 'work from home' spam pattern with promise of unrealistic earnings.",
  "status": "UNSAFE",
  "flag_category": "Spam",
  "confidence": 1.0
}

### OUTPUT FORMAT ###
You must return a raw JSON object with no markdown formatting.
{
  "reasoning": "A concise explanation of your step-by-step analysis.",
  "status": "SAFE" or "UNSAFE",
  "flag_category": "None" or "Politics" or "Spam" or "Irrelevant",
  "confidence": 0.0 to 1.0
}
"""

MODEL_NAME = "gemini-flash-latest"

# --- Pydantic Models ---
class ModerationRequest(BaseModel):
    text: str = Field(..., min_length=1, description="The content description to be moderated.")

class ModerationResponse(BaseModel):
    safe: bool = Field(..., description="True if content is safe, False if unsafe.")
    reasoning: Optional[str] = Field(None, description="Explanation for the decision.")
    category: Optional[str] = Field(None, description="Flag category if unsafe.")

# --- Service Initialization ---
app = FastAPI(
    title="ScholarShare Content Shield",
    description="Content Moderation Microservice using Gemini 1.5 Flash",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in real production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Dependencies ---
def get_model():
    # Model instantiation can be cached or refreshed here
    return genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=SYSTEM_PROMPT,
        generation_config={"response_mime_type": "application/json"}
    )

# --- Endpoints ---
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/moderate", response_model=ModerationResponse)
async def moderate_content(
    text: str = Body(..., media_type="text/plain", description="Raw text content to be moderated."),
    model=Depends(get_model)
):
    try:
        # Wrap input to match System Prompt expectations
        # We simulate a "title" since the prompt expects {title, description} often for context.
        # Using "User Submission" as generic title to focus analysis on the description.
        wrapped_input = {
            "title": "User Submission", 
            "description": text
        }
        

        prompt_content = json.dumps(wrapped_input)
        
        logger.info(f"Moderating content: {text[:50]}...")
        
        # Retry Logic for Rate Limits
        max_retries = 3
        retry_delay = 5  # Start with 5s
        
        response = None
        for attempt in range(max_retries):
            try:
                response = model.generate_content(prompt_content)
                break
            except Exception as e:
                # Check for 429 or Quota Exceeded in error message
                if "429" in str(e) or "Quota" in str(e):
                    logger.warning(f"Rate limit hit. Retrying in {retry_delay}s... (Attempt {attempt+1}/{max_retries})")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    raise e
        
        if not response:
             raise HTTPException(status_code=429, detail="Service busy. Please try again later.")
        
        # Parse result
        try:
            result_json = json.loads(response.text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON Parse Error from Gemini: {response.text}")
            raise HTTPException(status_code=500, detail="Invalid response from AI model.")

        is_safe = result_json.get("status") == "SAFE"
        
        logger.info(f"Result: {result_json.get('status')} | Reason: {result_json.get('reasoning')}")
        
        return ModerationResponse(
            safe=is_safe,
            reasoning=result_json.get("reasoning"),
            category=result_json.get("flag_category")
        )

    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error during moderation.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
