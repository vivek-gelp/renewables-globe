"""Entry for services/research/weather_spike: Spike: fetch the latest ECMWF IFS open-data run, decode it, write weather factors for the served"""
from .job import EC, HOSTS, germany_check, get_json, host_check, main

__all__ = ["EC", "HOSTS", "get_json", "host_check", "germany_check", "main"]
