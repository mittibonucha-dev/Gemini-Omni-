import os
from fastmcp import FastMCP
from google import genai

mcp = FastMCP("Gemini-Omni-Flash")
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

@mcp.tool()
def generate_video(prompt: str) -> str:
    """Gemini orqali video yaratish."""
    return f"So‘rov: {prompt}"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    mcp.run(transport="sse", host="0.0.0.0", port=port)
  
