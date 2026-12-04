#!/bin/sh
# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

set -e

# The application is copied here by the Dockerfile.  Use an explicit working
# directory so management commands cannot depend on the runtime's cwd.
cd /app/backend

python manage.py migrate --noinput
python manage.py site_content restore --if-empty
python manage.py ensure_admin
python manage.py site_defaults apply --if-new
python manage.py site_defaults push
python manage.py site_register
python manage.py default_links apply --refresh  # after site_register (the server only gives the keys to a known website); --refresh: keys and settings that changed on the easy2edit server come along with every update
python manage.py installations_config apply
python manage.py repair_installation
python manage.py collectstatic --noinput
exec "$@"
