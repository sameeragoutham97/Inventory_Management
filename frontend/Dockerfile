FROM node:20-slim

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json ./
RUN npm install

# Copy frontend code
COPY . .

# Expose React dev server port
EXPOSE 3000

# Default command (overridden by docker-compose for dev)
CMD ["npm", "start"]
