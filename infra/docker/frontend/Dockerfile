# Multi-stage: Vite React build → nginx static + API proxy
FROM node:20-alpine AS build

WORKDIR /app/ui/frontend
COPY ui/frontend/package.json ./
RUN npm install

COPY ui/frontend/ ./
ENV VITE_API_BASE=/api
ENV VITE_API_KEY=dev-local-key
RUN npm run build

FROM nginx:1.27-alpine

COPY infra/nginx/nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/ui/frontend/dist /usr/share/nginx/html

EXPOSE 80
