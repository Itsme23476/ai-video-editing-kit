# An example plan for a SCREEN RECORDING, to show the shape. It is made up: the words and word numbers belong to no real video.
# The words kept (word 8 to word 71 of an imaginary spreadsheet channel, camera in a round bubble bottom right):
#   "Stop typing your totals by hand. Click the cell under your numbers and press Alt and equals. That is it: the sum is there.
#    It works for three things: a column, a row, and a whole table at once. On a table of five hundred rows it saves you
#    about ten minutes. Try it on your own sheet today."

KEEP = [(8, 71)]                                     # whole sentences only; the tool cuts the pauses out
CAM = dict(x=1540, y=700, w=320, h=320, r=160)       # the camera box, read off work/grid.jpg; r = half the width because it is round

SCENES = [
    # 1. their own screen first, a caption inside the first second and a half
    dict(type='screen', tag=(8, 'Excel'), caps=[(9, '[stop] typing totals'), (15, 'click the [cell]')], zoom=[(15, 1.4)]),
    # 2. still the screen: the zoom moves to what they press, then back out
    dict(type='screen', start=20, caps=[(22, '[Alt] and [equals]'), (27, 'the [sum] is there')], zoom=[(22, 1.5), (30, 1)]),
    # 3. a short list said in one breath: steps that light up, the camera in the bubble
    dict(type='steps', start=31, title='It works for [three] things', steps=[(36, 'A column'), (38, 'A row'), (41, 'A whole table')]),
    # 4. back to the screen between two boards
    dict(type='screen', start=45, caps=[(49, '[five hundred] rows')], zoom=[(49, 1.3)]),
    # 5. a figure they say, counting up on its word
    dict(type='number', start=52, title='It [saves] you', number=(56, 10, '', ' min'), label='on a table of 500 rows'),
    # 6. the closing line on their own screen
    dict(type='screen', start=59, caps=[(61, 'try it [today]')]),
]
