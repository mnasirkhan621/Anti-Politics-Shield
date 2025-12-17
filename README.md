# Anti-Politics Shield

A robust, production-level Content Moderation Microservice using Python FastAPI and Google's Gemini Flash model. This service filters User-Generated Content (UGC) with a focus on academic safety, allowing educational content while blocking political, spam, and irrelevant material.

## Features

- **Text Moderation:** Classifies content as SAFE or UNSAFE.
- **Chain of Thought Analysis:** Uses advanced prompting to distinguish between academic study of politics (Safe) and political activism (Unsafe).
- **FastAPI:** High-performance asyncio-based API.
- **Gemini Integration:** Powered by Google's Gemini 1.5 Flash (configured as `gemini-flash-latest`).
- **Raw Text Support:** Simple API accepting raw text body.

## Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/mnasirkhan621/Anti-Politics-Shield.git
    cd Anti-Politics-Shield
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Environment Variables:**
    Create a `.env` file and add your Gemini API key:
    ```
    GEMINI_API_KEY=your_api_key_here
    ```

4.  **Run the Service:**
    ```bash
    python shield_service.py
    ```

## Usage

**Endpoint:** `POST /moderate`
**Headers:** `Content-Type: text/plain`
**Body:** Raw text to moderate.

**Example:**
```bash
curl -X POST "http://127.0.0.1:8000/moderate" \
     -H "Content-Type: text/plain" \
     -d "I am applying for a Masters in Political Science."
```

## Testing

Run the test suite:
```bash
python test_shield.py
```
