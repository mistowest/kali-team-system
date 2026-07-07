ARG NGINX_IMAGE=nginx:1.29.3-alpine

FROM ${NGINX_IMAGE}

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY . /usr/share/nginx/html/
