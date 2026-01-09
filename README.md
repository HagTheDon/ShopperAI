# ShopperAI — Setup Guide

## Project Overview

ShopperAI is an agentic AI system that demonstrates how autonomous agents
can reason, plan, and execute tasks using Google ADK and the Gemini API.
The project focuses on showcasing agent workflows, tool usage,
and memory-driven decision making in a shopping assistant context.


ShopperAI is an **Agentic AI application** built using **Google ADK** and the **Google Gemini API**.

All agent logic—including planning, execution, memory, and tools—is implemented in a single file:

```
agent.py
```

---

## Setup Instructions

### 1. Prerequisites

Ensure you have the following installed and configured:

* **Python 3.10+**
* A **Google AI Studio (Gemini) API key**

  * Billing **must be enabled**
  * Free-tier keys will stop working after a few requests

---

### 2. Clone the Repository

```bash
git clone https://github.com/HagTheDon/ShopperAI.git
cd ShopperAI
```

---

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Create the `.env` File (Environment Variables)

Create a `.env` file at the **root of the project** and add the following:

```env
# Google Gemini API
GOOGLE_API_KEY=YOUR_GEMINI_API_KEY

# Direct public image URL (ImgBB recommended)
USER_IMAGE=""

# Optional: enables real product search
# Get a trial key from https://serpapi.com/
SERPAPI_API_KEY=

# Models (defaults recommended)
ADK_MODEL=gemini-2.0-flash
TRYON_IMAGE_MODEL=gemini-2.5-flash-image
TRYON_VIDEO_MODEL=veo-3.1-fast-generate-preview
```

---

## How to Run the Agent

This project runs using the **Google ADK local web interface**.

### Step-by-step

1. **Activate your virtual environment** (if using one)

2. **Confirm `.env` is correctly configured**

3. **Navigate to the project directory**

   ```bash
   cd ShopperAI
   ```

4. **Start the ADK web interface**

   ```bash
   adk web --port 8001
   ```

   * The port is optional; you may use any free/open port

5. **Open the app in your browser**

   ```
   http://127.0.0.1:<port-number>
   ```

6. **In the ADK UI**

   * Select **`src`** as the agent in the left panel
   * Start your shopping experience

---

## Notes

* Ensure your API keys remain private
* Public image URLs are required for try-on functionality
* This setup is optimized for **local development and demos**

## Example Use Cases
- AI-powered product discovery
- Virtual try-on experimentation
- Agent-based decision making demos
- Rapid prototyping with Google ADK


## Troubleshooting

- If `adk` command is not found, ensure Google ADK is installed and available in your PATH
- If the app fails to start, verify that your `.env` file is correctly configured
- Ensure billing is enabled for your Gemini API key

