# Feel-Finder
An emotion detection website that helps users understand feelings on FaceBook posts better.

# Feel Finder 💭

Feel Finder is a web-based emotion and sentiment analysis application built with **Python and Flask** on the backend and **HTML & CSS** on the frontend.  
The project analyzes Facebook post comments using the **Facebook Graph API** and presents emotional insights through a clean, interactive interface.

---

## ✨ Features
- Fetches Facebook post comments using Graph API  
- Analyzes sentiment (positive, negative, neutral)  
- Flask-powered backend for data processing  
- Clean and responsive UI  

---

## 🛠️ Tech Stack
- **Backend:** Python, Flask  
- **Frontend:** HTML, CSS  
- **API:** Facebook Graph API  
- **Config:** Environment variables (`.env`)

---

## 🔐 Environment Setup

This project requires a **Facebook Graph API access token**.

A `.env` file is already included in the project.

### 👉 What you need to do
Open the `.env` file and replace this line:

```env
GRAPH_API_TOKEN=your access token here
