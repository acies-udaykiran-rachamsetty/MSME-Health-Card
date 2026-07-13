# MSME Financial Health Card - Proof of Concept (POC)

An AI/ML-driven web application that evaluates the financial health of MSMEs using alternate data sources (GST, UPI, Account Aggregator, and EPFO) instead of traditional financial documents.

This POC demonstrates how a bank or financial institution can expand their credit offerings to New-to-Credit (NTC) and New-to-Bank (NTB) MSMEs by generating a comprehensive, multi-dimensional health score.

## Architecture

The POC is split into a frontend dashboard and a backend API:

- **Frontend (`/frontend`)**: A pure HTML/CSS/JS single-page application. It features a premium, dark-themed UI with glassmorphism, animated gauges, and interactive Chart.js visualizations.
- **Backend (`/backend`)**: A FastAPI Python backend that serves synthetic MSME profiles, computes the 6-pillar financial scores, detects risks/strengths, and uses Google's Gemini AI to generate insights. It is configured with `mangum` to be AWS Lambda-ready.

## Prerequisites

- Python 3.9+
- A modern web browser
- *(Optional but recommended)* A free Google Gemini API key from [Google AI Studio](https://aistudio.google.com/) for AI-generated insights. If not provided, the app gracefully falls back to rule-based insights.

## How to Run Locally

You will need two terminal windows to run both the backend API and the frontend dashboard.

### 1. Start the Backend API

Open your first terminal and run:

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# (Optional) Set your Gemini API Key
# On Windows (PowerShell): $env:GEMINI_API_KEY="your-api-key"
# On Mac/Linux: export GEMINI_API_KEY="your-api-key"

# Start the FastAPI server
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```
The backend API will now be running at `http://localhost:8000`. You can view the API documentation at `http://localhost:8000/docs`.

### 2. Start the Frontend Dashboard

Open your second terminal and run:

```bash
cd frontend

# Start a simple Python HTTP server
python -m http.server 3000
```

### 3. View the App

Open your browser and navigate to: **http://localhost:3000**

## Features Demonstrated

1. **6-Pillar Scoring Model**: Evaluates Revenue Stability, Cash Flow Health, Tax Compliance, Digital Footprint, Workforce Stability, and Growth Trajectory.
2. **Realistic Synthetic Data**: 5 diverse MSME profiles (Manufacturing, Retail, IT, NTC Food business, and Logistics) with 24 months of simulated GST, UPI, AA, and EPFO data.
3. **Risk & Strength Detection**: Auto-detects anomalies like revenue cliffs, cash flow squeezes, or cheque bounces.
4. **AI Credit Insights**: Generates a natural language summary, risk narratives, and a credit recommendation based on the data.
5. **Ecosystem Readiness**: Shows mock integration status for ULI, OCEN, and AA.

## AWS Lambda Deployment

The backend is pre-configured with `mangum`. You can package the `backend` folder and deploy it directly to an AWS Lambda function with API Gateway. The `handler` is exposed in `main.py` as `handler = Mangum(app)`.
