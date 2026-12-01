import discord
from colorthief import ColorThief
from io import BytesIO

async def GetDominantRGB(user: discord.User) -> int:
    avatar = user.display_avatar
    data = await avatar.read()
    image = BytesIO(data)

    ct = ColorThief(image)
    r, g, b = ct.get_color(quality=10) # this is probably close enough to 10%
    rgb = (r << 16) | (g << 8) | b
    
    return rgb

async def EmbedPrep(user: discord.User):
    avatar = user.display_avatar
    data = await avatar.read()
    image = BytesIO(data)

    ct = ColorThief(image)
    dominant_color = ct.get_color(quality=51) # this is probably close enough to 10%
    rgb = (dominant_color[0] << 16) | (dominant_color[1] << 8) | dominant_color[2]

    return dominant_color


