from bericht_backend.services.mail_service import DOCX_SUBTYPE, MailService
from bericht_backend.utils.app_config import AppConfig


def test_build_message_attaches_word_document():
    service = MailService(AppConfig.from_env())

    msg = service.build_message("a@b.ch", "Bericht", "Anbei der Bericht", b"docx-bytes", "Bericht.docx")

    assert msg["From"] == "noreply@test.ch"
    assert msg["To"] == "a@b.ch"
    attachments = list(msg.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_filename() == "Bericht.docx"
    assert attachments[0].get_content_subtype() == DOCX_SUBTYPE
    assert attachments[0].get_content() == b"docx-bytes"
