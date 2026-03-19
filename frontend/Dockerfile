# ============================================================
# Frontend image — LLM Evidence-Aware Demo
# Build context: frontend/ directory
# ============================================================

FROM node:20-bookworm-slim

WORKDIR /app

# Install dependencies with the lock file for a reproducible build.
# This layer is cached until package.json or package-lock.json changes.
COPY package.json package-lock.json ./
RUN npm ci

# Copy the rest of the frontend source
COPY . .

EXPOSE 5173

# --host 0.0.0.0 makes the Vite dev server accessible from outside the
# container (necessary for Docker port publishing to reach the host).
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
