# An example plan, to show the shape. It is made up: the words and word numbers belong to no real video.
# The words kept (word 14 to word 75 of an imaginary bread channel):
#   "Most people kill their sourdough starter in the first week. Not because they forget to feed it. Because they feed it too much.
#    A starter needs three things: flour, water and time. Feed it once a day, same hour, same amount. Day three it smells like
#    nail polish. That is normal. Day seven it doubles in four hours. Now you can bake."
# The story in things: the starter (one tile, always the same) dies, gets fed, grows, and goes into the oven.

KEEP = [(14, 75)]                     # whole sentences only; the tool cuts the pauses out
FACE = dict(x=940, y=430, w=360)      # face centre and face width (ear to ear), read off work/grid.jpg

SCENES = [
    # 1. the speaker first: the starter drops in beside the head and turns red on "kill"
    dict(type='face', zoom=[(22, 1.12)], things=[
        dict(id='jar', kind='icon', icon='leaf', on=14, at=(400, 420), size=320, how='drop'),
        dict(id='cal', kind='icon', icon='calendar', on=22, at=(1500, 420), size=280, how='right', label='first week')],
        moves=[(16, 'jar', 'bad')]),
    # 2. a board: "forget to feed it" gets a cross, then "too much" pours into the starter as a stream
    dict(type='motion', start=24, things=[
        dict(id='jar', kind='icon', icon='leaf', on=24, at=(960, 480), size=360, how='cut'),
        dict(id='clock', kind='icon', icon='clock', on=27, at=(380, 480), size=260, how='left', label='forget'),
        dict(kind='swarm', of='icon', icon='plus', count=20, on=33, how='stream', frm=(1700, 200), to=(960, 480), spread=300, size=90),
        dict(kind='text', text='too [much]', on=35, at=(960, 860), size=130)],
        moves=[((27, .3), 'clock', 'bad'), (36, 'jar', 'bad')]),
    # 3. the speaker again, with a plain caption (now and then, not on every scene)
    dict(type='face', start=37, zoom=[(40, 1.1)], caps=[(40, '[three] things')], things=[
        dict(id='jar', kind='icon', icon='leaf', on=38, at=(1500, 420), size=320, how='pop')]),
    # 4. the three things, each cabled to the starter as it is said; then it is fed
    dict(type='motion', start=42, things=[
        dict(id='jar', kind='icon', icon='leaf', on=42, at=(420, 520), size=360, how='cut'),
        dict(id='a', kind='icon', icon='plate', on=42, at=(1000, 200), size=220, how='right', label='flour', side='right'),
        dict(id='b', kind='icon', icon='cloud', on=43, at=(1000, 520), size=220, how='right', label='water', side='right'),
        dict(id='c', kind='icon', icon='clock', on=45, at=(1000, 840), size=220, how='right', label='time', side='right')],
        moves=[(42, 'a', 'link', 'jar'), (43, 'b', 'link', 'jar'), (45, 'c', 'link', 'jar'), (46, 'jar', 'hot'), (48, 'a', 'into', 'jar'), (51, 'b', 'into', 'jar'), (53, 'c', 'into', 'jar')]),
    # 5. something flies past behind the head and turns the starter into something else
    dict(type='face', start=55, zoom=[(60, 1.1)], things=[
        dict(id='jar', kind='icon', icon='leaf', on=55, at=(1500, 420), size=320, how='pop', label='day three'),
        dict(id='smell', kind='icon', icon='fire', on=58, at=(380, 420), size=240, how='pop', back=True)],
        moves=[(60, 'smell', 'into', 'jar'), (64, 'jar', 'good')]),
    # 6. a figure they say, counting up while the starter doubles in size
    dict(type='motion', start=65, things=[
        dict(id='jar', kind='icon', icon='leaf', on=65, at=(560, 520), size=300, how='cut', label='day seven'),
        dict(kind='num', value=4, suf=' hours', on=70, at=(1180, 420), size=300)],
        moves=[(68, 'jar', 'to', (560, 480, 1.9)), (71, 'jar', 'good')]),
    # 7. the closing line: one big word around the head
    dict(type='face', start=72, zoom=[(72, 1.06)], big=(75, 'BA|KE')),
]
