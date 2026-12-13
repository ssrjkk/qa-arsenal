FROM node:24-bookworm-slim AS dependencies
WORKDIR /app
COPY package*.json ./
RUN npm ci --no-audit --no-fund

FROM dependencies AS mock
COPY mock-server.js mock-client.js ./
CMD ["node", "mock-server.js"]

FROM dependencies AS tests
RUN npx playwright install --with-deps chromium
COPY . .
ENV CI=true
CMD ["npm", "test"]
