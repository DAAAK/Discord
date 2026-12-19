# Image du site d'administration (API Express + site Angular servi par l'API).
# À construire depuis la RACINE du repo (l'API lit shared/modules.json) :
#   docker build -f web/Dockerfile -t discord-bot-admin .

FROM node:22-slim AS site
WORKDIR /repo/web/app
COPY web/app/package.json web/app/package-lock.json ./
RUN npm ci
COPY web/app ./
RUN npx ng build

FROM node:22-slim AS api
WORKDIR /repo/web/api
COPY web/api/package.json web/api/package-lock.json ./
RUN npm ci
COPY web/api ./
RUN npm run build && npm prune --omit=dev

FROM node:22-slim
ENV NODE_ENV=production PORT=3000
WORKDIR /repo
COPY shared shared
COPY --from=api /repo/web/api/dist web/api/dist
COPY --from=api /repo/web/api/node_modules web/api/node_modules
COPY --from=api /repo/web/api/package.json web/api/package.json
COPY --from=site /repo/web/app/dist web/app/dist
WORKDIR /repo/web/api
EXPOSE 3000
CMD ["node", "dist/server.js"]
