import google.auth
from google.auth.transport.requests import Request
from google.oauth2 import service_account
import os

def get_credentials():
    """
    Retrieves Google Cloud credentials from the environment.
    Assumes GOOGLE_APPLICATION_CREDENTIALS is set.
    """
    creds, project = google.auth.default()
    return creds, project
