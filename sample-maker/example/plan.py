# An example plan, to show the shape. It is made up: the words and word numbers belong to no real video.
# The words kept (word 14 to word 75 of an imaginary bread channel):
#   "Most people kill their sourdough starter in the first week. Not because they forget to feed it. Because they feed it too much.
#    A starter needs three things: flour, water and time. Feed it once a day, same hour, same amount. Day three it smells like
#    nail polish. That is normal. Day seven it doubles in four hours. Now you can bake."

KEEP = [(14, 75)]                     # whole sentences only; the tool cuts the pauses out
FACE = dict(x=940, y=430, w=360)      # face centre and face width (ear to ear), read off work/face.jpg

SCENES = [
    # 1. the speaker first, a caption inside the first second and a half, a punch-in on the stressed word
    dict(type='face', tag=(14, 'Sourdough'), caps=[(16, '[kill] their starter'), (21, 'in the [first week]')], zoom=[(21, 1.12)]),
    # 2. "not this, but that": the first card is struck out, the second is the answer
    dict(type='cards', start=24, title='[Why] it dies', cards=[(27, 'Forget', 'to feed it', 'bad'), (32, 'Too much', 'feeding', 'hot')]),
    # 3. back to the speaker between two boards
    dict(type='face', start=36, caps=[(38, '[three] things')], zoom=[(38, 1.1)]),
    # 4. a short list said in one breath: steps that light up
    dict(type='steps', start=40, title='A starter [needs]', steps=[(40, 'Flour'), (41, 'Water'), (43, 'Time')]),
    # 5. the speaker beside the next list
    dict(type='split', start=44, title='[Feed] it', items=[(46, 'Once a day'), (49, 'Same hour'), (51, 'Same amount')]),
    # 6. three captions in four seconds
    dict(type='face', start=53, caps=[(54, '[day three]'), (58, 'smells like [nail polish]'), (61, "that's [normal]")], zoom=[(58, 1.14)]),
    # 7. a figure they say, counting up on its word
    dict(type='number', start=63, title='Day [seven]', number=(67, 4, '', ' hours'), label='to double in size'),
    # 8. the closing line: one big word around the head
    dict(type='face', start=70, zoom=[(70, 1.06)], big=(72, 'BA|KE'), caps=[(71, 'now you can [bake]')]),
]
