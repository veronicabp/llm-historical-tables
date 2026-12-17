import base64
import csv
import cv2
import math
import numpy as np
import openai
import os
import pandas as pd
import pytesseract
import re
import requests
import sys
import tkinter as tk
import time
import us
import getpass
import copy
import dotenv
import torch
import json
import transformers
import logging
import glob
import random
import ast
import itertools
import warnings
import io
import anthropic

from pydantic import BaseModel, Field
from typing import List, Optional

from google.api_core.exceptions import DeadlineExceeded

from google import genai
from google.genai import types

import pandas.api.types as ptypes

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import matplotlib.patches as patches

from num2words import num2words

from transformers import AutoImageProcessor, TableTransformerForObjectDetection

from tqdm import tqdm

from io import StringIO
from io import BytesIO

from PIL import Image, ImageTk, ImageDraw, ImageFont

from pytesseract import Output

from tkinter import ttk
from tkinter import Tk, Label, Frame, Button

from pathlib import Path
from sklearn.utils import Bunch

import statsmodels.formula.api as smf

from dateutil.parser import parse
import datetime

# from llamaapi import LlamaAPI

import textdistance

# Set the logging level for transformers to ERROR to suppress warnings and info messages
logging.getLogger("transformers").setLevel(logging.ERROR)
