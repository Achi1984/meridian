"""Public historical contracts. No current listings filter."""
import csv, io, json, time, urllib.parse, urllib.request, zipfile, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

BASE = 'data/futures/um/'
PREFIX = BASE+'monthly/klines/'
S3 = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?'


def fetch(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url,timeout=35) as f:
                return f.read()
        except Exception as e:
            if i==3 or getattr(e,'code',0)==404:
                raise
            time.sleep(2**i)


def rows(path):
    z = zipfile.ZipFile(io.BytesIO(fetch('https://data.binance.vision/'+urllib.parse.quote(path))))
    return z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()


