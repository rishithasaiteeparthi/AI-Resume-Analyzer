import pytest

from resume_analyzer.parser import ResumeParseError, extract_text_from_bytes


def test_bytes_text_file_is_read():
    assert "Python" in extract_text_from_bytes(b"I know Python", "resume.txt")


def test_bytes_unsupported_type_raises():
    with pytest.raises(ResumeParseError):
        extract_text_from_bytes(b"data", "resume.exe")
