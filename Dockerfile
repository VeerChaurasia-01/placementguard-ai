# Stage 1: Build React + Vite frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Production Python + Flask + AI/RAG runtime
FROM python:3.12-slim

# Create non-root user (required by Hugging Face Spaces)
RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    HF_HOME=/home/user/.cache/huggingface \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    DATA_DIR=/app/data \
    EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 \
    GROQ_MODEL=llama-3.3-70b-versatile \
    AUTO_LOAD_SAMPLES=true

WORKDIR /app

# Install CPU-only PyTorch first to keep image smaller & faster, then backend deps
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r backend/requirements.txt

# Pre-download HuggingFace embedding model for fast startup
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# Copy application code & built frontend
COPY config ./config
COPY core ./core
COPY prompts ./prompts
COPY backend ./backend
COPY data/sample_documents ./data/sample_documents
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Ensure writable data directories for non-root HF user
RUN mkdir -p /app/data/uploads /app/data/faiss_index && \
    chown -R user:user /app /home/user

USER user

EXPOSE 7860

CMD ["gunicorn", "backend.app:app", "--bind", "0.0.0.0:7860", "--workers", "1", "--threads", "4", "--timeout", "180"]
