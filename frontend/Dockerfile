FROM node:22-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
EXPOSE 5173 5174
CMD ["npm", "run", "dev:innovative", "--", "--host", "0.0.0.0"]
