"""Packaged Windows tutor and non-interactive installation diagnostic."""

import multiprocessing
import sys


def run():
    import main

    if "--check-tutor" not in sys.argv:
        return main.main()
    import json
    import os
    import tempfile
    from pathlib import Path

    from PySide6.QtCore import QTimer

    from app.cognition.classroom_v6 import Session
    from app.cognition.study_notes import bounds
    from ui.classroom_v6 import Classroom

    result = {}
    original = Classroom.show

    def show(room):
        original(room)

        def check():
            try:
                synth = room.tts.synthesizer
                from app.cognition.study_notes import complete_outline
                from app.education.process_examples import ground_plates
                from app.voice.local import Recognizer
                result["features"]=[complete_outline.__name__,ground_plates.__name__]
                result["controls"]=[room.institution.placeholderText(),room.quiz_button.text(),
                                    room.guardian_preview.text(),room.focus_opt.isEnabled(),room.delivery_speed.count()]
                asr=Recognizer()
                result.update(
                    visible=room.isVisible(),
                    ready=room.create.isEnabled(),
                    mic=room.recording,
                    count=bounds(
                        Session("Demo", "Beginner", "Science", "Water cycle", instructions="8 sections")
                    ),
                )
                for key, line in (
                    ("English", "Watch the drops on a cold glass."),
                    ("Hindi", "पानी की बूँदें कहाँ से आईं?"),
                    ("Hinglish", "सोचो, पानी की ये drops कहाँ से आईं?"),
                ):
                    clip = synth.wav(line)
                    result[key] = len(clip or b"")
                    if key=="English" and clip:
                        try:
                            result["recognition"]=asr.transcribe(clip,"en")
                        except (RuntimeError,ValueError,OSError) as exc:
                            result["recognition_error"]=str(exc)
            except Exception as e:  # noqa: BLE001 - report installation failures to the diagnostic file
                result["error"] = str(e)
            finally:
                room.close()

        QTimer.singleShot(200, check)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        os.environ["GUTS_DATA_DIR"] = folder
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        Classroom.show = show
        main.main()
    Path("tutor-check.json").write_text(json.dumps(result), encoding="utf8")
    return int(
        not (
            result.get("ready")
            and result.get("visible")
            and not result.get("mic")
            and all(result.get(k, 0) > 44 for k in ("English", "Hindi", "Hinglish"))
        )
    )


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(run())
