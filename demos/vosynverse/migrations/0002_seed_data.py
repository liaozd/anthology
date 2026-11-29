"""Seed the library with stable public sample content so the demo is
usable on first open. Reverse deletes the seeded rows."""
from django.db import migrations

VIDEO_URL = "https://media.w3.org/2010/05/sintel/trailer.mp4"
AUDIO_URL = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"
IMAGE_URL = "https://picsum.photos/id/1015/1200/800"

VIDEO_SEGMENTS = [
    (0.0, 8.0, "In a world of ice and ancient towers, a lone warrior walks."),
    (8.0, 16.0, "Sintel crosses a harsh land in search of a lost friend."),
    (16.0, 26.0, "She remembers the day she found the wounded dragon."),
    (26.0, 36.0, "Their bond grew through the seasons they shared."),
    (36.0, 46.0, "Now the trail leads her to the dragon's lair."),
    (46.0, 52.0, "The final battle awaits at the end of the world."),
]

AUDIO_SEGMENTS = [
    (0.0, 12.0, "The track opens with a steady synth groove."),
    (12.0, 24.0, "A melodic lead fades in over the rhythm section."),
    (24.0, 36.0, "The drums pick up, driving the arrangement forward."),
    (36.0, 48.0, "A bridge drops the energy before the final refrain."),
    (48.0, 60.0, "The theme returns and carries the song to its close."),
]


def seed(apps, schema_editor):
    MediaItem = apps.get_model("vosynverse", "MediaItem")
    TranscriptSegment = apps.get_model("vosynverse", "TranscriptSegment")

    video = MediaItem.objects.create(
        title="Sintel Trailer",
        summary=(
            "Open-source animated short trailer (Blender Foundation) used to "
            "demo video playback, the transcript panel and translation."
        ),
        type="video",
        source_url=VIDEO_URL,
        tags=["video", "animation", "sample"],
    )
    for order, (start, end, text) in enumerate(VIDEO_SEGMENTS):
        TranscriptSegment.objects.create(
            media=video, order=order, start=start, end=end, text=text
        )

    audio = MediaItem.objects.create(
        title="SoundHelix #1",
        summary="Public synth-music sample used to demo the audio player and the transcript panel.",
        type="audio",
        source_url=AUDIO_URL,
        tags=["audio", "music", "sample"],
    )
    for order, (start, end, text) in enumerate(AUDIO_SEGMENTS):
        TranscriptSegment.objects.create(
            media=audio, order=order, start=start, end=end, text=text
        )

    MediaItem.objects.create(
        title="Why word-for-word translation is not enough",
        summary="A short article used to demo the reading view, TTS read-aloud and whole-text translation.",
        type="text",
        text_body=(
            "Good localization is not word substitution: it carries the context, "
            "the rhythm and the cultural references along with the words.\n\n"
            "Consider a simple greeting: the literal meaning is the same, but "
            "different languages demand different levels of formality and "
            "different forms of address. True real-time localization makes those "
            "judgments in milliseconds.\n\n"
            "That is exactly the problem Vosyn set out to solve: keeping video, "
            "audio and text expressive in every language — not subtitles pasted "
            "over the picture, but voice and text that speak your language.\n\n"
            "For platform engineering this means three pipelines: transcription "
            "(turning speech into timed text), translation (meaning- and "
            "culture-preserving conversion) and synthesis (turning the "
            "translation back into natural speech).\n\n"
            "This demo focuses on the first two: a timed transcript panel and "
            "LLM-driven translation."
        ),
        tags=["text", "localization"],
    )

    MediaItem.objects.create(
        title="Valley Light",
        summary="Sample image used to demo the image viewer.",
        type="image",
        source_url=IMAGE_URL,
        tags=["image", "sample"],
    )


def unseed(apps, schema_editor):
    MediaItem = apps.get_model("vosynverse", "MediaItem")
    MediaItem.objects.filter(
        title__in=[
            "Sintel Trailer",
            "SoundHelix #1",
            "Valley Light",
            "Why word-for-word translation is not enough",
        ]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("vosynverse", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
