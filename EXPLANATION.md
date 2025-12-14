# Explanation

## Reasoning Process
The agent uses a **deterministic, stage-based reasoning model** rather than an open-ended chat loop.

The workflow progresses through fixed stages:
1) Load user image from environment
2) Ask for product request
3) Retrieve and display products
4) Offer try-on
5) Generate try-on images
6) Ask user to select one
7) Generate a short video
8) Conclude and offer next purchase

Each stage ensures all required inputs exist before advancing.

---

## Stage Machine
The current stage is stored in `tool_context.state["shop:stage"]`.

Typical transitions:
- `products_shown` → `tryon_ready`
- `tryon_ready` → `video_generating`
- `video_generating` → `video_ready`

This makes the agent’s reasoning transparent and auditable.

---

## Planning Style
Planning is **explicit and deterministic**:
- No free-form ReAct loops
- No speculative tool calls
- Each tool is called only when the workflow reaches the appropriate stage

This approach improves reliability, reproducibility, and review clarity for a hackathon setting.

---

## Memory Usage
All memory is session-scoped and stored in `tool_context.state`.

Key memory fields:
- `shop:user_photo_artifact`
- `shop:products`
- `shop:tryon_images`
- `shop:video_artifact`
- `shop:stage`

This memory is sufficient to maintain continuity without external storage.

---

## Tool Integration Logic

### User Image Loader
- Ensures the agent always has a valid user image before proceeding.
- Uses a direct public URL to simplify the demo environment.

### Product Search
- Retrieves exactly 3 products to keep the decision space manageable.
- Product metadata and images are stored for downstream steps.

### Try-On Image Generation
- Combines user and product images in a single Gemini call.
- Prompt instructions emphasize identity preservation and realism.

### Video Generation
- Converts a selected try-on image into a short video.
- Runs asynchronously and logs progress until completion.

---

## Limitations
- Product relevance depends on SerpAPI results (or mock data).
- Try-on realism depends on image quality and angles.
- Video generation time varies depending on system load.
- Identity preservation is prompt-based, not biometric.

---

## Design Rationale
This single-file design was chosen intentionally to:
- Make the agent logic easy to follow end-to-end
- Emphasize agentic reasoning and tool orchestration over boilerplate
