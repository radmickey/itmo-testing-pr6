from fastapi import FastAPI


def create_application(db=None, external=None, clock=None):
    return FastAPI()
