'''An image no loader holds the pixels of is saved from its texture.

Image.save() takes the pixels its loader holds, or else those of the
texture it has. A loader that has the image drawn into the texture on the
GPU holds none, and until the texture is asked for there is none either: the
image was not saved, and save() returned False. Asking for the texture makes
it.
'''
from py_patcher import *  # type: ignore


@merge
class Image:

    @modify
    def save():
        replace('if pixels is None and self._texture: ...',
                'if pixels is None and self.texture: ...')
