from django import forms

from .models import MediaItem


class AddMediaForm(forms.ModelForm):
    transcript = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
        label="Transcript lines (optional, video/audio only)",
        help_text=(
            "One segment per line: start_seconds end_seconds text. "
            "E.g. 0.0 8.0 In a world of ice and ancient towers."
        ),
    )

    class Meta:
        model = MediaItem
        fields = ["type", "title", "summary", "source_url", "text_body"]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 2}),
            "text_body": forms.Textarea(attrs={"rows": 6}),
        }

    def clean_transcript(self):
        """Parse "start end text" lines into segment dicts; reject bad lines."""
        raw = self.cleaned_data.get("transcript") or ""
        parsed = []
        for lineno, line in enumerate(raw.splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 2)
            if len(parts) < 3:
                raise forms.ValidationError(
                    f"Line {lineno} is malformed (expected: start_seconds end_seconds text)."
                )
            try:
                start = float(parts[0])
                end = float(parts[1])
            except ValueError:
                raise forms.ValidationError(f"Line {lineno}: times must be numbers.")
            if start < 0 or end <= start:
                raise forms.ValidationError(
                    f"Line {lineno}: invalid time range (0 ≤ start < end)."
                )
            text = parts[2].strip()
            if not text:
                raise forms.ValidationError(f"Line {lineno}: missing text.")
            parsed.append({"order": len(parsed), "start": start, "end": end, "text": text})
        self.parsed_transcript = parsed
        return raw

    def clean(self):
        cleaned = super().clean()
        media_type = cleaned.get("type")
        source_url = (cleaned.get("source_url") or "").strip()
        text_body = (cleaned.get("text_body") or "").strip()

        if media_type == MediaItem.Type.TEXT:
            if not text_body:
                self.add_error("text_body", "Text items require body text.")
        else:
            if not source_url:
                self.add_error("source_url", "Video/audio/image items require a media URL.")
            elif not source_url.lower().startswith(("http://", "https://")):
                self.add_error("source_url", "Only http(s) media URLs are supported.")
        return cleaned
