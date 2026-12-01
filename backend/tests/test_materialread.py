# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The material of the customer (a PDF, pictures): the colours are measured and the facts of the text are found, so the questionnaire is filled from it."""
import io

from PIL import Image, ImageDraw

from apps.core import materialread, sitecreator


def _page(bg, blocks):
    im = Image.new("RGB", (400, 300), bg)
    d = ImageDraw.Draw(im)
    for box, col in blocks:
        d.rectangle(box, fill=col)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


BURGUNDY, OLIVE, CREAM, INK = (122, 30, 51), (190, 180, 30), (251, 245, 243), (40, 20, 25)


def test_the_colours_of_a_pink_burgundy_design_are_measured():
    pal = materialread.palette([_page(CREAM, [((0, 0, 400, 140), BURGUNDY), ((20, 160, 120, 200), OLIVE), ((200, 220, 380, 240), INK)])])
    assert pal["mode"] == "light"
    r, g, b = (int(pal["primary"][i:i + 2], 16) for i in (1, 3, 5))
    assert r > g and r > 90 and g < 80  # the burgundy, not the cream paper
    assert pal["bg"].startswith("#f") and pal["card"] == "#ffffff"  # the cream page and a white card
    assert pal["secondary"] != pal["primary"] and pal["text"] != pal["bg"]


def test_a_dark_design_is_dark_mode_with_a_dark_background():
    pal = materialread.palette([_page((20, 8, 14), [((100, 100, 300, 200), (70, 20, 35)), ((10, 10, 60, 40), (230, 200, 120))])])
    assert pal["mode"] == "dark" and int(pal["bg"][1:3], 16) < 80


def test_nothing_readable_gives_an_empty_palette():
    assert materialread.palette([]) == {} and materialread.palette([b"not a picture"]) == {}


def test_the_text_gives_hex_colours_fonts_and_the_kind_of_menu():
    f = materialread.text_facts("Design 02 Verticale navigatie. Colours #7a1e33 and #BEB41E. Headings in Playfair Display, premium editorial feel.")
    assert f["hex"] == ["#7a1e33", "#beb41e"] and "Playfair Display" in f["fonts"] and f["nav"] == "vertical" and {"premium", "editorial"} <= set(f["mood"])


def test_the_measured_colours_become_the_colours_of_the_design_unless_the_customer_has_his_own():
    pal = {"primary": "#7a1e33", "secondary": "#beb41e", "bg": "#fbf5f3", "card": "#ffffff", "text": "#281419", "mode": "light"}
    b = sitecreator._colors_from_material({"name": "X"}, pal, {})
    assert b["colors"]["primary"] == "#7a1e33" and b["color_mode"] == "light" and b["colors_from_material"]
    assert sitecreator._colors_from_material({"colors": {"primary": "#111111"}}, pal, {})["colors"] == {"primary": "#111111"}  # his own colours stay
    assert "colors" not in sitecreator._colors_from_material({"locked": ["colors"]}, pal, {})  # and locked colours too
    assert sitecreator._colors_from_material({}, pal, {"hex": ["#010203"]})["colors"]["primary"] == "#010203"  # a hex colour in the text wins


def test_the_designer_is_told_what_was_read_and_must_use_it():
    block = materialread.facts_block({"primary": "#7a1e33", "secondary": "#beb41e", "bg": "#fbf5f3", "card": "#ffffff", "text": "#281419", "mode": "light", "accents": ["#7a1e33"]}, {"hex": ["#7a1e33"], "fonts": ["Fraunces"], "nav": "vertical", "mood": []}, "designs.pdf")
    assert "#7a1e33" in block and "Fraunces" in block and "vertical navigation" in block
    assert "MEASURED colours" in materialread.MATERIAL_RULE and "EVERY answer" in materialread.MATERIAL_RULE
    assert "MEASURED in the pictures of designs.pdf" in sitecreator.uploads_text({"uploads": [{"name": "designs.pdf", "pages": 3, "text": "hello", "palette": {"primary": "#7a1e33", "secondary": "#beb41e", "bg": "#fff", "card": "#fff", "text": "#000", "mode": "light"}, "facts": {}}]})


def test_removing_the_files_takes_their_colours_away(db):
    from apps.core.models import SiteDesignJob

    job = SiteDesignJob.objects.create(brief={"name": "X", "colors": {"primary": "#7a1e33"}, "colors_from_material": True, "uploads": [{"id": "u1", "name": "a.pdf", "images": []}]})
    sitecreator.remove_upload(job, "u1")
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert "colors" not in b and "colors_from_material" not in b and b["uploads"] == []


def test_files_added_before_the_measuring_are_measured_when_the_chat_goes_on(db, tmp_path):
    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage

    key = default_storage.save("designs/test/up-old-0.jpg", ContentFile(_page(CREAM, [((0, 0, 400, 140), BURGUNDY), ((20, 160, 120, 200), (230, 190, 190))])))
    b = sitecreator._ensure_material_read({"name": "X", "uploads": [{"id": "u1", "name": "a.pdf", "text": "Modern Sidebar", "images": [key]}]})
    assert b["uploads"][0]["palette"]["primary"] and b["uploads"][0]["facts"]["nav"] == "vertical" and b["colors"]["primary"] == b["uploads"][0]["palette"]["primary"]
    guessed = sitecreator._ensure_material_read({"colors": {"primary": "#d4a017"}, "color_mode": "dark", "uploads": [{"id": "u1", "name": "a.pdf", "text": "", "images": [key]}]})
    assert guessed["colors"]["primary"] == b["colors"]["primary"] and guessed["color_mode"] == "light"  # the guess of the designer is replaced by the colours of the files
    default_storage.delete(key)


def test_a_file_that_was_just_added_replaces_the_colours_that_were_guessed():
    pal = {"primary": "#7a1e33", "secondary": "#e7cbcb", "bg": "#f5e7e7", "card": "#ffffff", "text": "#4d1515", "mode": "light"}
    guessed = {"colors": {"primary": "#d4a017", "bg": "#101828"}, "color_mode": "dark"}
    assert sitecreator._colors_from_material(guessed, pal, {})["colors"]["primary"] == "#d4a017"  # not forced: the guess stays
    forced = sitecreator._colors_from_material(guessed, pal, {}, force=True)
    assert forced["colors"]["primary"] == "#7a1e33" and forced["color_mode"] == "light"
    assert sitecreator._colors_from_material({**guessed, "locked": ["colors"]}, pal, {}, force=True)["colors"]["primary"] == "#d4a017"


def test_the_plan_gets_the_designs_of_the_customer_and_the_rules_for_alternatives():
    assert "Which design should I follow" in materialread.MATERIAL_RULE
    import inspect

    src = inspect.getsource(sitecreator._site_plan)
    assert "DESIGNS OF THE CUSTOMER" in src and "upload_shots(b, 4)" in src and "up_imgs + only_refs" in src


def test_a_pdf_with_several_pages_lets_the_customer_choose_the_page_of_the_design(db, tmp_path):
    import io as _io
    import shutil

    import pytest
    from django.core.files.uploadedfile import SimpleUploadedFile

    if not shutil.which("pdftoppm"):
        pytest.skip("pdftoppm is not installed")
    from apps.core.models import SiteDesignJob

    red = Image.new("RGB", (400, 300), (250, 245, 243))
    ImageDraw.Draw(red).rectangle((0, 0, 400, 150), fill=(150, 20, 40))
    blue = Image.new("RGB", (400, 300), (245, 247, 250))
    ImageDraw.Draw(blue).rectangle((0, 0, 400, 150), fill=(20, 40, 150))
    buf = _io.BytesIO()
    red.save(buf, "PDF", save_all=True, append_images=[blue, red])
    job = SiteDesignJob.objects.create(brief={"name": "X"})
    ups = sitecreator.add_upload(job, SimpleUploadedFile("designs.pdf", buf.getvalue(), content_type="application/pdf"))
    assert ups[0]["thumbs"] and len(ups[0]["thumbs"]) == 3 and ups[0]["selected"] == [1]  # the first page until chosen
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert b["colors"]["primary"].startswith("#") and int(b["colors"]["primary"][1:3], 16) > int(b["colors"]["primary"][5:7], 16)  # red page: red brand colour
    job.refresh_from_db()
    after = sitecreator.set_upload_pages(job, ups[0]["id"], [2])
    b2 = SiteDesignJob.objects.get(pk=job.pk).brief
    assert after[0]["selected"] == [2] and len(b2["uploads"][0]["images"]) == 1 and int(b2["colors"]["primary"][5:7], 16) > int(b2["colors"]["primary"][1:3], 16)  # blue page: blue colours
    assert len(sitecreator.upload_shots(b2, 8)) == 1  # only the chosen page goes to the designer
    job.refresh_from_db()
    sitecreator.set_upload_pages(job, ups[0]["id"], [1, 3])
    assert len(sitecreator.upload_shots(SiteDesignJob.objects.get(pk=job.pk).brief, 8)) == 2
    import pytest as _p

    job.refresh_from_db()
    with _p.raises(ValueError):
        sitecreator.set_upload_pages(job, ups[0]["id"], [])
    sitecreator.remove_upload(job, ups[0]["id"])
    assert not SiteDesignJob.objects.get(pk=job.pk).brief["uploads"]


def test_the_first_question_of_a_pdf_with_pages_is_only_the_page_and_a_too_long_answer_is_asked_in_pieces(db, monkeypatch):
    from apps.core.models import SiteDesignJob

    job = SiteDesignJob.objects.create(status="draft", brief={"name": "X", "chat": True, "uploads": [{"id": "u1", "name": "a.pdf", "pages": 3, "text": "t", "images": ["k1"], "page_keys": ["k1", "k2", "k3"], "page_texts": ["a", "b", "c"], "page_thumbs": ["", "", ""], "selected": [1]}]})
    monkeypatch.setattr(sitecreator.ai, "available", lambda: True)
    asked = []
    monkeypatch.setattr(sitecreator, "_ask", lambda *a, **k: asked.append(1) or "{}")
    sitecreator.chat(job, "Maak een website")
    job.refresh_from_db()
    q = job.messages[-1]["questions"]
    assert not asked and len(q) == 1 and q[0]["id"] == "design_source" and q[0]["options"] == ["Pagina 1", "Pagina 2", "Pagina 3"]  # no AI call: only this question
    assert sitecreator._needs_design_page(job.brief, job.messages) is None  # asked once
    assert sitecreator._needs_design_page({"uploads": job.brief["uploads"], "page_confirmed": True}, []) is None
    assert sitecreator._needs_design_page(job.brief, []) is not None


def test_a_too_long_chat_answer_is_retried_in_two_small_pieces():
    import inspect

    src = inspect.getsource(sitecreator._chat)
    assert "PIECE_QUESTIONS" in src and "PIECE_BRIEF" in src and '"afgebroken" not in str(e_)' in src
    assert "PIECE 1 OF 2" in sitecreator.PIECE_QUESTIONS and "PIECE 2 OF 2" in sitecreator.PIECE_BRIEF


def test_the_answer_about_the_page_sets_the_pages_of_the_design_and_goes_on(db, monkeypatch):
    from apps.core.models import SiteDesignJob

    up = {"id": "u1", "name": "a.pdf", "pages": 3, "text": "t", "images": ["k1"], "page_keys": ["k1", "k2", "k3"], "page_texts": ["a", "b", "c"], "page_thumbs": ["", "", ""], "selected": [1]}
    job = SiteDesignJob.objects.create(status="draft", brief={"name": "X", "chat": True, "uploads": [up]})
    monkeypatch.setattr(sitecreator.ai, "available", lambda: True)
    monkeypatch.setattr(sitecreator, "_ask", lambda *a, **k: "{}")
    sitecreator.chat(job, "Maak een website")
    job.refresh_from_db()
    sitecreator.save_answers(job, len(job.messages) - 1, {"design_source": ["Pagina 2", "Pagina 3"]}, {})
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert b["page_confirmed"] and b["uploads"][0]["selected"] == [2, 3] and b["uploads"][0]["images"] == ["k2", "k3"]
    assert sitecreator._needs_design_page(b, SiteDesignJob.objects.get(pk=job.pk).messages) is None


def test_unsplash_is_the_standard_photo_source_and_istock_gets_a_notice(db, monkeypatch):
    from apps.core.models import SiteDesignJob

    job = SiteDesignJob.objects.create(status="draft", brief={"name": "X"})
    monkeypatch.setattr(sitecreator, "pexels_key", lambda: "p")
    monkeypatch.setattr(sitecreator, "unsplash_key", lambda: "u")
    assert sitecreator.photo_source(job) == "unsplash"  # not Pexels, not iStock
    monkeypatch.setattr(sitecreator, "unsplash_key", lambda: "")
    assert sitecreator.photo_source(job) == "pexels"
    monkeypatch.setattr(sitecreator, "pexels_key", lambda: "")
    assert sitecreator.photo_source(job) == "istock"  # only when no free source is linked
    monkeypatch.setattr(sitecreator, "unsplash_key", lambda: "u")
    assert sitecreator.photo_source(SiteDesignJob.objects.create(status="draft", brief={"photo_source": "istock"})) == "istock"  # or when the customer chooses it
    monkeypatch.setattr(sitecreator, "unsplash_key", lambda: "")
    monkeypatch.setattr(sitecreator, "_ask", lambda *a, **k: '{"searches": []}')
    sitecreator.auto_photos(job.pk, job)
    msgs = SiteDesignJob.objects.get(pk=job.pk).messages
    assert any(m.get("istock_notice") and "niet rechtenvrij" in m["text"] for m in msgs)


def test_upload_page_image_gives_full_size_data_url(db):
    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage

    from apps.core import sitecreator

    key = default_storage.save("designs/test-pg-1.jpg", ContentFile(b"\xff\xd8\xff\xd9"))
    job = type("J", (), {"brief": {"uploads": [{"id": "u1", "page_keys": [key]}]}})()
    assert sitecreator.upload_page_image(job, "u1", "1")["image"].startswith("data:image/jpeg;base64,")
    for bad in ("0", "2", "x"):
        try:
            sitecreator.upload_page_image(job, "u1", bad)
            assert False
        except ValueError:
            pass
    default_storage.delete(key)


def test_the_creator_takes_files_up_to_40_mb():
    from apps.core import sitecreator

    assert sitecreator.DOC_MAX == 40 * 2**20  # a PDF of designs of 12 MB is no problem
