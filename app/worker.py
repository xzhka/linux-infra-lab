import logging, time, urllib.request

logging.basicConfig(filename="/var/log/myapp/worker.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
logging.info("worker starting")
while True:
    try:
        urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=2)
        logging.info("health check OK")
    except Exception as e:
        logging.error("health check FAILED: %s", e)
    time.sleep(5)
