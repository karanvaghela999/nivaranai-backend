from google.cloud.speech_v2.types import cloud_speech
# import dir  <-- Removed incorrect import
print(dir(cloud_speech))
try:
    print(cloud_speech.AutoDecodingConfig)
except AttributeError:
    print("AutoDecodingConfig not found in cloud_speech")

from google.cloud import speech_v2
print("speech_v2 dir:", dir(speech_v2))
try:
    print(speech_v2.AutoDecodingConfig)
except AttributeError:
    print("AutoDecodingConfig not found in speech_v2")
