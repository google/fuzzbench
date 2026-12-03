#!/bin/bash -ex
# Copyright 2020 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Script to run on creation of the dispatcher container.
# Configures dispatcher container and runs the dispatcher script.

# Start cloud_sql_proxy in the background and wait for it to listen on :5432
# before launching dispatcher.py.
cloud_sql_proxy -instances="$CLOUD_SQL_INSTANCE_CONNECTION_NAME" &
cloud_sql_proxy_pid=$!

# Setup source code if not already unpacked by the VM startup bootstrap.
if [ ! -f "${WORK}/src/experiment/dispatcher.py" ]; then
  gsutil -m rsync -r "${EXPERIMENT_FILESTORE}/${EXPERIMENT}/input" "${WORK}"
  mkdir -p "${WORK}/src"
  tar -xvzf "${WORK}/src.tar.gz" -C "${WORK}/src"
fi

cloud_sql_ready=0
for _ in $(seq 1 30); do
  if python3 -c "import socket; socket.create_connection(('127.0.0.1', 5432), 1).close()" 2>/dev/null; then
    cloud_sql_ready=1
    break
  fi
  if ! kill -0 "${cloud_sql_proxy_pid}" 2>/dev/null; then
    echo "cloud_sql_proxy exited unexpectedly" >&2
    exit 1
  fi
  sleep 1
done
if [ "${cloud_sql_ready}" -ne 1 ]; then
  echo "Timed out waiting for cloud_sql_proxy on 127.0.0.1:5432" >&2
  exit 1
fi

# Start dispatcher using GCE Application Default Credentials (metadata server).
# FORCE_NOT_LOCAL avoids utils.is_local() metadata probes across spawned
# workers, GOOGLE_CLOUD_PROJECT provides an explicit project fallback, and
# GCE_METADATA_TIMEOUT increases the per-attempt timeout in google-auth.
PYTHONPATH=${WORK}/src \
    FORCE_NOT_LOCAL=1 \
    GOOGLE_CLOUD_PROJECT=${CLOUD_PROJECT} \
    GCE_METADATA_TIMEOUT=10 \
    python3 "${WORK}/src/experiment/dispatcher.py"
