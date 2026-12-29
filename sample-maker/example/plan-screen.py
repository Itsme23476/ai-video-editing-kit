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
    dict(type='screen', start=20, zoom=[(22, 1.5), (30, 1)], things=[
        dict(id='sum', kind='icon', icon='plus', on=22, at=(960, 380), size=300, how='drop', label='Alt and equals', fill=True)], moves=[(27, 'sum', 'good')]),
    # 3. a short list said in one breath: three things, each cabled to the key as it is said, the camera in the bubble
    dict(type='motion', start=31, things=[
        dict(id='sum', kind='icon', icon='plus', on=31, at=(420, 520), size=360, how='cut', fill=True),
        dict(id='a', kind='icon', icon='chart', on=36, at=(1000, 200), size=220, how='right', label='a column', side='right'),
        dict(id='b', kind='icon', icon='link', on=38, at=(1000, 520), size=220, how='right', label='a row', side='right'),
        dict(id='c', kind='icon', icon='box', on=41, at=(1000, 840), size=220, how='right', label='a whole table', side='right')],
        moves=[(36, 'sum', 'link', 'a'), (38, 'sum', 'link', 'b'), (41, 'sum', 'link', 'c')]),
    # 4. back to the screen between two boards
    dict(type='screen', start=45, caps=[(49, '[five hundred] rows')], zoom=[(49, 1.3)]),
    # 5. a figure they say, counting up on its word
    dict(type='number', start=52, title='It [saves] you', number=(56, 10, '', ' min'), label='on a table of 500 rows'),
    # 6. the closing line on their own screen
    dict(type='screen', start=59, caps=[(61, 'try it [today]')]),
]
