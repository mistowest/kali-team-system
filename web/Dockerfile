#ARG NGINX_IMAGE=nginx:1.29.3-alpine

#FROM ${NGINX_IMAGE}

#COPY nginx.conf /etc/nginx/conf.d/default.conf
#COPY . /usr/share/nginx/html/

ARG NGINX_IMAGE=nginx:1.29.3-alpine
FROM ${NGINX_IMAGE}
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/
COPY static/ /usr/share/nginx/html/static/
