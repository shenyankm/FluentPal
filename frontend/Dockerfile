FROM node:22-alpine

WORKDIR /app

RUN corepack enable pnpm

COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY frontend/package.json frontend/package.json
RUN pnpm install --frozen-lockfile

COPY frontend frontend

EXPOSE 3000

CMD ["pnpm", "--dir", "frontend", "dev", "--hostname", "0.0.0.0"]
