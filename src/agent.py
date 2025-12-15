import os
import time
import uuid
import logging
import inspect
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from google import genai
from google.genai import types

from google.adk.agents import Agent
from google.adk.tools import ToolContext, FunctionTool

# =============================================================================
# ShopperAI (Single-File Implementation)
# =============================================================================
# This file intentionally contains the complete agent (planning + execution +
# memory + tools) in one place for hackathon review clarity.
#
# Concept mapping (implemented via structure + ADK state):
# - Planner (conceptual): The INSTRUCTION string defines the deterministic flow.
# - Executor (conceptual): Tool functions below perform each step.
# - Memory: tool_context.state stores session state (products, artifacts, stage).
# - Observability: logging + ADK traces show tool calls and async progress.
# =============================================================================

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
# Loads environment variables (e.g., GOOGLE_API_KEY, USER_IMAGE, SERPAPI_API_KEY)
# from src/.env (or wherever your runtime points), without hardcoding secrets.
load_dotenv()

# Enables INFO-level logs for observability (tool execution + Veo polling logs).
logging.basicConfig(level=logging.INFO)

# Model selection via env vars with safe defaults.
# - TRYON_IMAGE_MODEL: used for image editing / try-on image generation
# - TRYON_VIDEO_MODEL: used for Veo-based video generation
IMAGE_MODEL = os.getenv("TRYON_IMAGE_MODEL", "gemini-2.5-flash-image")
VIDEO_MODEL = os.getenv("TRYON_VIDEO_MODEL", "veo-3.1-fast-generate-preview")

# User photo is loaded from a direct public URL for reliability in demo settings.
# (e.g., ImgBB direct JPG URL)
USER_IMAGE_URL = os.getenv("USER_IMAGE", "").strip()

# Gemini client (picks up GOOGLE_API_KEY / GEMINI_API_KEY automatically).
client = genai.Client()


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _safe_filename(prefix: str, ext: str) -> str:
    """Generate a unique filename for artifacts to avoid collisions per session."""
    return f"{prefix}_{uuid.uuid4().hex}.{ext}"


def _download_bytes(url: str, timeout_s: int = 30) -> bytes:
    """
    Download bytes from a public URL.
    Used for:
    - USER_IMAGE (user photo)
    - product thumbnails (from SerpAPI / mock URLs)
    """
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, timeout=timeout_s, headers=headers, allow_redirects=True)
    r.raise_for_status()
    return r.content


def _extract_first_image_bytes(resp: Any) -> Optional[bytes]:
    """
    Extract the first returned image from a Gemini generate_content response.
    The image typically arrives as inline_data bytes in the response parts.
    """
    try:
        parts = resp.candidates[0].content.parts or []
        for p in parts:
            if getattr(p, "inline_data", None) and getattr(p.inline_data, "data", None):
                return p.inline_data.data
    except Exception:
        pass
    return None


async def _maybe_await(x):
    """
    ADK methods may be sync or async depending on version.
    This helper lets us call either safely without changing tool behavior.
    """
    return await x if inspect.isawaitable(x) else x


def _truncate(u: str, n: int = 90) -> str:
    """Truncate long URLs for cleaner error messages/logs."""
    return u if len(u) <= n else u[:n] + "..."


# -----------------------------------------------------------------------------
# Tools
# -----------------------------------------------------------------------------
# Each tool is a single, scoped capability the agent can call.
# The agent progresses deterministically through stages tracked in state:
# - user_photo_set -> products_shown -> tryon_ready -> video_generating -> video_ready

async def load_user_image_from_env(tool_context: ToolContext) -> dict:
    """
    Tool: Load the user image from USER_IMAGE_URL and store it as an ADK artifact.

    Why this tool exists:
    - Browser uploads can be inconsistent across local environments.
    - A direct URL-based approach is reliable for hackathon demos.

    Writes to memory (tool_context.state):
    - shop:user_photo_artifact: artifact filename for the user photo
    - shop:stage: "user_photo_set"
    """
    # If already loaded in this session, reuse the same artifact.
    existing = tool_context.state.get("shop:user_photo_artifact")
    if existing:
        return {
            "status": "success",
            "message": "User image already loaded.",
            "user_photo_artifact": existing,
        }

    # Defensive check: USER_IMAGE must be set.
    if not USER_IMAGE_URL:
        return {
            "status": "error",
            "error_message": "USER_IMAGE env var not set (must be direct JPG URL).",
        }

    # Download the user image bytes (public URL).
    try:
        img_bytes = _download_bytes(USER_IMAGE_URL)
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to download USER_IMAGE: {_truncate(USER_IMAGE_URL)} | {e}",
        }

    # Save the user image as an artifact so it appears in ADK UI (and can be loaded later).
    fname = _safe_filename("user_image", "jpg")
    await _maybe_await(
        tool_context.save_artifact(
            fname,
            types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
        )
    )

    # Memory updates: downstream tools rely on this artifact name.
    tool_context.state["shop:user_photo_artifact"] = fname
    tool_context.state["shop:stage"] = "user_photo_set"

    return {
        "status": "success",
        "message": f"Loaded user image from USER_IMAGE: {_truncate(USER_IMAGE_URL)}",
        "user_photo_artifact": fname,
    }


async def search_products(query: str, tool_context: ToolContext) -> dict:
    """
    Tool: Search for up to 3 products that match the user's query. 

    Behavior:
    - If SERPAPI_API_KEY is present: uses SerpAPI Google Shopping results.
    - Otherwise: returns a mock list of 3 products for demo reliability.

    Artifacts:
    - Downloads each product image and saves it as an artifact.

    Writes to memory (tool_context.state):
    - shop:products: list of product dicts (including image_artifact)
    - shop:query: the user query
    - shop:stage: "products_shown"
    """
    query = (query or "").strip()
    if not query:
        return {"status": "error", "error_message": "Query was empty."}

    serp_key = os.getenv("SERPAPI_API_KEY")
    products: List[Dict[str, Any]] = []

    # Real product search (optional)
    if serp_key:
        params = {"engine": "google_shopping", "q": query, "api_key": serp_key, "hl": "en", "gl": "us"}
        url = f"https://serpapi.com/search.json?{urlencode(params)}"
        try:
            data = requests.get(url, timeout=25).json()
            for i, item in enumerate((data.get("shopping_results") or [])[:3]):
                products.append(
                    {
                        "id": str(i + 1),
                        "title": item.get("title"),
                        "price": item.get("price"),
                        "description": (item.get("snippet") or "")[:280],
                        "buy_url": item.get("link"),
                        "image_url": item.get("thumbnail"),
                    }
                )
        except Exception as e:
            return {"status": "error", "error_message": f"Search failed: {e}"}

    # Mock fallback ensures the agent is still runnable without external keys.
    if not products:
        products = [
            {
                "id": "1",
                "title": "Ray-Ban Wayfarer Classic",
                "price": "$129",
                "description": "Classic Wayfarer sunglasses.",
                "buy_url": "https://www.ray-ban.com",
                "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/54/Sunglasses_%28example%29.jpg/640px-Sunglasses_%28example%29.jpg",
            },
            {
                "id": "2",
                "title": "Ray-Ban Aviator",
                "price": "$163",
                "description": "Iconic aviator frame.",
                "buy_url": "https://www.ray-ban.com",
                "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0a/Sunglasses_in_store.jpg/640px-Sunglasses_in_store.jpg",
            },
            {
                "id": "3",
                "title": "Ray-Ban Clubmaster",
                "price": "$152",
                "description": "Browline-inspired design.",
                "buy_url": "https://www.ray-ban.com",
                "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/01/Sunglasses.jpg/640px-Sunglasses.jpg",
            },
        ]

    # Save product images into artifacts for downstream processing and UI display.
    for p in products:
        try:
            img_bytes = _download_bytes(p["image_url"])
            fname = _safe_filename(f"product_{p['id']}", "jpg")
            await _maybe_await(
                tool_context.save_artifact(
                    fname,
                    types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                )
            )
            p["image_artifact"] = fname
        except Exception:
            # If image fetch fails, we still keep the product metadata.
            p["image_artifact"] = None

    # Memory updates: next steps rely on this list and stage.
    tool_context.state["shop:products"] = products
    tool_context.state["shop:query"] = query
    tool_context.state["shop:stage"] = "products_shown"

    return {"status": "success", "products": products}


async def generate_tryon_images(tool_context: ToolContext) -> dict:
    """
    Tool: Generate try-on images (user wearing each of the 3 products).

    Inputs (from memory):
    - shop:user_photo_artifact
    - shop:products (each with image_artifact)

    Uses:
    - IMAGE_MODEL (Gemini image-capable model) via generate_content
    - Multimodal prompt + (user image bytes) + (product image bytes)

    Outputs:
    - 3 try-on PNG artifacts
    - Memory updates:
      - shop:tryon_images
      - shop:stage: "tryon_ready"
    """
    user_art = tool_context.state.get("shop:user_photo_artifact")
    products = tool_context.state.get("shop:products") or []

    if not user_art or not products:
        return {"status": "error", "error_message": "Missing user image or products."}

    # Load the user photo artifact bytes for multimodal generation.
    user_part = await _maybe_await(tool_context.load_artifact(user_art))
    user_bytes = user_part.inline_data.data

    results = []

    # Generate try-on for the first 3 products only (fixed choice for demo consistency).
    for p in products[:3]:
        # Load the product image artifact bytes.
        prod_part = await _maybe_await(tool_context.load_artifact(p["image_artifact"]))

        # Prompt instructs identity preservation and realistic product placement.
        prompt = f"""
You are an expert photo editor.

Edit the PERSON in the first image so they are wearing the PRODUCT in the second image.
Preserve identity, lighting, and realism.

Product: {p['title']}
"""

        # Gemini image generation call: returns an image response modality.
        resp = client.models.generate_content(
            model=IMAGE_MODEL,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=prompt),
                        types.Part.from_bytes(data=user_bytes, mime_type="image/jpeg"),
                        types.Part.from_bytes(
                            data=prod_part.inline_data.data,
                            mime_type="image/jpeg",
                        ),
                    ],
                )
            ],
            config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
        )

        # Extract returned image bytes and save as an artifact.
        out = _extract_first_image_bytes(resp)
        if not out:
            continue

        out_name = _safe_filename("tryon", "png")
        await _maybe_await(
            tool_context.save_artifact(
                out_name,
                types.Part.from_bytes(data=out, mime_type="image/png"),
            )
        )

        results.append({"product_id": p["id"], "tryon_artifact": out_name})

    # Memory updates: used to ask user selection + enable video generation step.
    tool_context.state["shop:tryon_images"] = results
    tool_context.state["shop:stage"] = "tryon_ready"

    return {"status": "success", "tryon_images": results}


# -----------------------------------------------------------------------------
# ✅ Video Tool (6s, fast, no trimming, fixed image input for SDK compatibility)
# -----------------------------------------------------------------------------
async def generate_3s_video_from_tryon(selected_tryon_artifact: str, tool_context: ToolContext) -> dict:
    """
    Tool: Generate a short video from a selected try-on image artifact.

    Why this tool exists:
    - Adds a "final output" step for the demo (short video clip).
    - Uses Veo model via Gemini API, which runs as an async operation.

    Observability:
    - Logs progress ("Generating video... Xs elapsed") while polling.

    Memory updates:
    - shop:stage: "video_generating" -> "video_ready"
    - shop:video_artifact: final MP4 artifact filename
    """
    selected_tryon_artifact = (selected_tryon_artifact or "").strip()
    if not selected_tryon_artifact:
        return {"status": "error", "error_message": "selected_tryon_artifact was empty."}

    # Stage update: used by docs/demo and for clarity in traces.
    tool_context.state["shop:stage"] = "video_generating"

    # Load the selected try-on image artifact bytes.
    part = await _maybe_await(tool_context.load_artifact(selected_tryon_artifact))
    if not part or not getattr(part.inline_data, "data", None):
        return {"status": "error", "error_message": f"Could not load artifact: {selected_tryon_artifact}"}

    # SDK compatibility note:
    # Some SDK versions don't support types.Image.from_bytes().
    # The Part.as_image() approach is broadly compatible for Veo input.
    image_part = types.Part.from_bytes(data=part.inline_data.data, mime_type="image/png")
    image_for_veo = image_part.as_image()

    # Prompt emphasizes subtle motion while preserving the exact look of the reference image.
    prompt = (
        "Create a short photorealistic product try-on video from the reference image. "
        "Very subtle motion only (micro head movement or slow zoom). "
        "Keep person and product identical. No scene changes."
    )

    # Veo video generation parameters:
    # - duration_seconds: 6 seconds (short demo clip)
    # - resolution: 720p for faster generation
    config = types.GenerateVideosConfig(
        duration_seconds=6,
        resolution="720p",
        number_of_videos=1,
    )

    logging.info("Starting Veo video generation (model=%s, duration=6s, 720p)...", VIDEO_MODEL)

    # Start async generation operation.
    op = client.models.generate_videos(
        model=VIDEO_MODEL,
        prompt=prompt,
        image=image_for_veo,
        config=config,
    )

    # Poll until operation completes; logs provide a "loader" signal in terminal.
    started = time.time()
    while not op.done:
        logging.info("Generating video... %ss elapsed", int(time.time() - started))
        time.sleep(5)
        op = client.operations.get(op)

    # Download the generated video to local disk.
    video = op.response.generated_videos[0]
    client.files.download(file=video.video)

    tmp = _safe_filename("tryon_video_generated", "mp4")
    video.video.save(tmp)

    # Save the final MP4 to ADK artifacts (so it appears in UI).
    with open(tmp, "rb") as f:
        vid_bytes = f.read()

    out_art = _safe_filename("tryon_video", "mp4")
    await _maybe_await(
        tool_context.save_artifact(
            out_art,
            types.Part.from_bytes(data=vid_bytes, mime_type="video/mp4"),
        )
    )

    # Memory updates: marks workflow completion for the video step.
    tool_context.state["shop:video_artifact"] = out_art
    tool_context.state["shop:stage"] = "video_ready"

    return {
        "status": "success",
        "video_artifact": out_art,
        "model": VIDEO_MODEL,
        "duration_seconds": 6,
        "note": "Used Part.as_image() for SDK compatibility; no trimming performed.",
    }


# -----------------------------------------------------------------------------
# Agent
# -----------------------------------------------------------------------------
# Tool registry: these are the only capabilities the agent is allowed to call.
# Using FunctionTool exposes each Python function as a tool to the ADK agent.
TOOLS = [
    FunctionTool(func=load_user_image_from_env),
    FunctionTool(func=search_products),
    FunctionTool(func=generate_tryon_images),
    FunctionTool(func=generate_3s_video_from_tryon),
]

# Planner (conceptual):
# This instruction is the deterministic workflow policy. The LLM follows this
# to decide what tool to call next and what to ask the user at each stage.
INSTRUCTION = """
At the start, address user by the name Sam and ask What product the user wants to buy. 
Search products, offer try-on, call load_user_image_from_env() and confirm success, generate images, then generate a short video.
"""

# Root agent: ADK expects a module-level root agent definition.
# The model here is used for orchestration (tool selection + conversation).
root_agent = Agent(
    name="virtual_tryon_shopping_agent",
    model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
    instruction=INSTRUCTION,
    tools=TOOLS,
)
