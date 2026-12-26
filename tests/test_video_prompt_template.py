"""Custom wrapper substitutes only known tokens and does not append defaults."""
import test_generation_queue as fixture
from pydantic import ValidationError
app=fixture.app
raw='  A person says {duration}.\nNext line.  '
r=app.VideoRequest(prompt=raw,prompt_template='{prompt}',duration=10,size='9:16')
assert app.build_video_prompt(r)==raw
r.prompt_template='BEGIN {prompt} END {duration} {aspect_ratio} {resolution}'
assert app.build_video_prompt(r)=='BEGIN '+raw+' END 10 9:16 720x1280'
r.prompt_template='{reference_instruction}\n{prompt}\n{channel_instruction}'
assert 'Muse 内置通道' in app.build_video_prompt(r)
try:app.VideoRequest(prompt='hello',prompt_template='no placeholder')
except ValidationError:pass
else:raise AssertionError('missing content token accepted')
legacy=app.build_video_prompt(app.VideoRequest(prompt='legacy',duration=10,size='9:16'))
assert 'legacy' in legacy and 'Muse 内置通道' in legacy and '10' in legacy
print('PASS: raw content, single-pass tokens, durations, legacy defaults and missing-token validation')
