ARG NGINX_IMAGE
FROM ${NGINX_IMAGE}
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY dist/static /usr/share/nginx/html/static
COPY dist/ /usr/share/nginx/html/
