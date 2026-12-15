"""R035 combine reviewed graphics with alternate audio and subtitle tracks."""
from . import recovery_caption_timeline as timeline
from . import recovery_graphics as graphics
from . import recovery_dub_delivery as dub
from . import recovery_multilingual_mux as multi


def compose(mp4, alternate, original_srt, dub_srt, doc, locale, overlays,
            font, confirmed, embed, ffmpeg, ffprobe):
    """Private derivative only. Each stage verifies preservation of upstream media."""
    if confirmed is not True or type(embed) is not bool:
        raise ValueError('Explicit graphics review required')
    items = graphics.validate(doc, overlays)
    timeline.read_srt(doc, original_srt)
    timeline.read_srt({**doc, 'captions_sha256': timeline.sha(dub_srt)}, dub_srt)
    rendered, report = graphics.render(mp4, doc, items, font, ffmpeg, ffprobe)
    dual = dub.mux(rendered, alternate, doc, locale, ffmpeg, ffprobe)
    final = multi.mux(dual, original_srt, dub_srt, doc, locale, ffmpeg, ffprobe) if embed else dual
    name = 'localized-multilingual.mp4' if embed else 'localized-dual-audio.mp4'
    manifest = dict(policy='GRAPHICS_THEN_DUAL_AUDIO_THEN_OPTIONAL_SUBTITLES',
                    source_sha256=timeline.sha(mp4), graphics=report,
                    alternate_wav_sha256=timeline.sha(alternate),
                    dual_audio_sha256=timeline.sha(dual),
                    final_sha256=timeline.sha(final), final_file=name,
                    embedded_subtitles=embed, requires_final_review=True,
                    publication_authorized=False)
    return name, final, manifest
