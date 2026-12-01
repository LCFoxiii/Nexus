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

async def EmbedPrep(user: discord.User, title: str, desc: str):
    rgb = await GetDominantRGB(user)
    
    embed = discord.Embed(
        title=title,
        description=desc,
        color=discord.Color(rgb)
    )

    embed.set_footer(text="Made with 💜 by the Nexus team")
    
    return embed
