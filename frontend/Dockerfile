# ---- deps: install dependencies only (cached unless package*.json changes) --
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
# `npm ci` is stricter about lockfile/package.json sync than `install`; this
# environment's npm hits a false-positive EUSAGE on optional native deps
# (e.g. @parcel/watcher's node-addon-api) even against a freshly generated
# lockfile, so `install` is used here instead.
RUN npm install

# ---- builder: compile the standalone production bundle --------------------
FROM node:22-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

# Baked into the client bundle at build time — empty string means "same
# origin", i.e. requests go through whatever reverse-proxies this app.
ARG NEXT_PUBLIC_API_URL=""
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

RUN npm run build

# ---- runner: minimal runtime image, no source or node_modules -------------
FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production

RUN addgroup --system --gid 1001 nodejs \
 && adduser  --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
