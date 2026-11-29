from io import BytesIO

from PIL import Image, ImageOps


def store_business_logo(upload):
    """Resize an uploaded logo and return compact, database-ready WebP data."""
    upload.seek(0)
    with Image.open(upload) as source:
        image = ImageOps.exif_transpose(source)
        image.thumbnail((640, 640), Image.Resampling.LANCZOS)
        has_alpha = 'A' in image.getbands() or 'transparency' in image.info
        image = image.convert('RGBA' if has_alpha else 'RGB')
        output = BytesIO()
        image.save(output, format='WEBP', quality=86, method=6)
    return output.getvalue(), 'image/webp'
