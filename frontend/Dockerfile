# ---- Stage 1: Build Angular Application ----
# Use a specific Node version suitable for Angular 20
FROM node:22-alpine as build

# Set working directory
WORKDIR /app

# Copy package.json first for better caching
COPY package.json ./

# Install dependencies. If package-lock.json exists, npm ci is preferred for reproducibility.
# We'll use npm install here, which works even if package-lock.json isn't present initially.
# It will generate a package-lock.json if one doesn't exist.
RUN npm install

# Copy the rest of the application source code
COPY . .

# Build the application for production. Output goes to /app/dist/frontend/browser
# The --configuration production flag ensures optimizations.
RUN npm run build -- --configuration production


# ---- Stage 2: Serve Application with Nginx ----
# Use a lightweight Nginx image
FROM nginx:1.27-alpine

# Remove default Nginx static assets
RUN rm -rf /usr/share/nginx/html/*

# Copy built application artifacts from the 'build' stage
# The path /app/dist/frontend/browser matches the default Angular build output path.
# Double-check your angular.json if you customize 'outputPath'.
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html

# Optional: If you need specific routing rules (e.g., for Angular Router's HTML5 mode),
# you would create an nginx.conf file locally and copy it here:
# COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80 (standard HTTP port Nginx listens on)
EXPOSE 80

# Command to start Nginx in the foreground so Docker can track the process
CMD ["nginx", "-g", "daemon off;"]

