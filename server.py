
import os
import uuid
import base64
from pathlib import Path

from fastmcp import FastMCP
from google import genai
from google.genai import interactions
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse

mcp = FastMCP("Gemini-Omni")

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

VIDEO_DIR = Path("/tmp/gemini_videos")
VIDEO_DIR.mkdir(exist_ok=True)


@mcp.tool()
def ask_gemini(
    prompt: str,
    previous_interaction_id: str = ""
) -> str:
    """Gemini bilan suhbatlashish."""
    args = {
        "model": "gemini-3.8-flash",
        "input": prompt
    }

    if previous_interaction_id:
        args["previous_interaction_id"] = previous_interaction_id

    result = client.interactions.create(**args)

    return (
        f"Gemini javobi:\n{result.output_text}\n\n"
        f"Interaction ID: {result.id}"
    )


@mcp.tool()
def generate_video(
    prompt: str,
    duration: str = "10s",
    aspect_ratio: str = "9:16",
    resolution: str = "720p"
) -> str:
    """Gemini Omni orqali haqiqiy video yaratishni boshlash."""
    if duration not in [
        f"{i}s" for i in range(3, 16)
    ]:
        return "Davomiylik 3s dan 15s gacha bo‘lishi kerak."

    if aspect_ratio not in ["9:16", "16:9"]:
        return "Format 9:16 yoki 16:9 bo‘lishi kerak."

    if resolution not in ["360p", "720p", "1080p", "4k"]:
        return "Ruxsat etilgan sifat: 360p, 720p, 1080p yoki 4k."

    result = client.interactions.create(
        model="gemini-omni-1.2-flash",
        input=prompt,
        background=True,
        generation_config=interactions.GenerationConfig(
            video_config=interactions.VideoConfig(
                task="text_to_video"
            )
        ),
        response_format=interactions.VideoResponseFormat(
            aspect_ratio=aspect_ratio,
            duration=duration,
            resolution=resolution
        )
    )

    return (
        "Video yaratish boshlandi.\n"
        f"Video ID: {result.id}\n"
        "Natijani check_video orqali tekshiring."
    )


@mcp.tool()
def check_video(interaction_id: str) -> str:
    """Video tayyor bo‘lganini tekshirish va havola olish."""
    result = client.interactions.get(id=interaction_id)

    if result.status != "completed":
        return f"Video holati: {result.status}"

    contents = [
        item
        for step in result.steps
        if step.type == "model_output"
        for item in step.content
        if getattr(item, "data", None)
    ]

    if not contents:
        return "Video fayli javobda topilmadi."

    filename = f"{uuid.uuid4().hex}.mp4"
    filepath = VIDEO_DIR / filename

    filepath.write_bytes(
        base64.b64decode(contents[0].data)
    )

    return (
        "Video tayyor!\n"
        f"Video havolasi: {os.environ['PUBLIC_URL']}/videos/{filename}"
    )


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request):
    return JSONResponse({"status": "online"})


@mcp.custom_route("/videos/{filename}", methods=["GET"])
async def serve_video(request: Request):
    filename = request.path_params["filename"]

    if not filename.endswith(".mp4") or "/" in filename:
        return JSONResponse({"error": "Noto‘g‘ri fayl nomi"}, status_code=400)

    filepath = VIDEO_DIR / filename

    if not filepath.is_file():
        return JSONResponse({"error": "Video topilmadi"}, status_code=404)

    return FileResponse(filepath, media_type="video/mp4")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=port
    )
