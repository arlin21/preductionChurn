# --- Étape 1 : compilation de l'application Vite ---
FROM node:20-alpine AS build

WORKDIR /app

# L'URL de l'API est injectée au moment du build (argument docker-compose).
ARG VITE_API_BASE_URL=http://localhost:8000/api
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build

# --- Étape 2 : serveur statique (Vite preview) sur le port 5173 ---
FROM node:20-alpine AS runtime

WORKDIR /app
ENV NODE_ENV=production

COPY --from=build /app/package.json ./package.json
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist

EXPOSE 5173

CMD ["npm", "run", "preview", "--", "--host", "--port", "5173"]
