# Dockerfile for Nginx serving static frontend
FROM nginx:1.27-alpine

# Remove default nginx static assets
RUN rm -rf /usr/share/nginx/html/*

# Copy frontend static assets
COPY public /usr/share/nginx/html/public
COPY static /usr/share/nginx/html/static
COPY templates /usr/share/nginx/html/templates
# Copy HTML pages to root for nginx routing
COPY templates/pages/*.html /usr/share/nginx/html/

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Start nginx
CMD ["nginx", "-g", "daemon off;"]