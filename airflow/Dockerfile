FROM apache/airflow:slim-3.4.1-python3.12
# dbt and the pipeline's scripts live in their own environment, so their packages
# never clash with Airflow's
COPY dbt/requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/pipeline \
 && /home/airflow/pipeline/bin/pip install --no-cache-dir -r /tmp/requirements.txt
