# ShopperAI - Setup Guide

This repository contains an Agentic AI application built using **Google ADK** and the **Google Gemini API**.  
All agent logic (planning, execution, memory, and tools) is implemented in a single file: `agent.py`.

---

## Setup Instructions

### 1. Prerequisites
- Python **3.10+**
- A **Google AI Studio (Gemini) API key**
- Key had to be billing enabled, free account will runout after few tries
- 

---

### 2. Clone the Repository

git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>

### 4. Install Dependencies
pip install -r requirements.txt

### 5. Environment Variables (Add to .env file in src)

GOOGLE_API_KEY=YOUR_GEMINI_API_KEY

- Direct public image URL (ImgBB recommended)
USER_IMAGE=""

- Optional: enables real product search, get trial key from https://serpapi.com/
SERPAPI_API_KEY=

- Models (defaults recommended)
ADK_MODEL=gemini-2.0-flash
TRYON_IMAGE_MODEL=gemini-2.5-flash-image
TRYON_VIDEO_MODEL=veo-3.1-fast-generate-preview

### How to Run the Agent

This project runs using the Google ADK local web interface.

 - Ensure your virtual environment is active

- Ensure .env is correctly configured

- Open terminal and navigate to repo folder - ShopperAI 
- Start ADK Web with adk web --port 8001
- Port is optional, select free open port
- Go to http://127.0.0.1:<port-number> in browser
- select "src" as agent in left terminal
- Start your shopping experience


