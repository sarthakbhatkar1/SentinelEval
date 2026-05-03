FROM node:20-alpine AS build

WORKDIR /app
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install
COPY frontend/ ./

# Accept the backend URL at build time so Vite can bake it into the bundle.
# On Railway: pass --build-arg VITE_API_BASE_URL=${{BackendService.RAILWAY_PUBLIC_DOMAIN}}
# Locally:    omit the arg; client.js falls back to http://localhost:8000
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
