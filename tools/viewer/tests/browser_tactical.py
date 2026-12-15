"""Tactical Preview is available before a save, without editing or triggering a build."""


def check_tactical(page):
    before = page.evaluate("viewer.changes()")
    page.locator('#viewsButton').click()
    page.locator('#editTactical').click()
    page.wait_for_selector('#tacticalPanel')
    page.keyboard.press('Delete')
    page.keyboard.press('Control+v')
    assert page.evaluate("viewer.changes()") == before
    page.keyboard.press('Escape')
    page.wait_for_selector('#tacticalPanel', state='hidden')
    page.keyboard.press('Shift+v')
    page.wait_for_selector('#tacticalPanel')
    page.keyboard.press('Shift+n')
    page.wait_for_selector('#tacticalPanel', state='hidden')
    assert page.evaluate("viewer.changes()") == before
