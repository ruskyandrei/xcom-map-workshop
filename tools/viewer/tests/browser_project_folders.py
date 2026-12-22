"""Project folders on a temporary viewer. Run with unittest discover -s tools/viewer/tests -p browser_project_folders.py."""
import json
from pathlib import Path
import tempfile
import unittest

from playwright.sync_api import sync_playwright

from browser_smoke import REPO, browser_choice, check_output_names, open_viewer, start_server, stop_server, type_project_name


def check(browser, url, root, shots):
    errors = []
    page = open_viewer(browser, url + '?map=URB_Bar', errors)
    page.set_default_timeout(8500)
    locate = page.locator
    click = page.click

    def menu(action):
        click('#projectButton')
        click('#project' + action)

    def add_folder(name):
        locate('.folderdialog input').fill(name)
        click('.folderdialog button.primary')
        locate('.folderdialog').wait_for(state='detached')

    def save_to(folder):
        page.wait_for_function('() => !document.querySelector("#fileOk").disabled')
        assert locate('#fileDestination').input_value() == folder
        assert folder + '/Quayside.json' in locate('#filePath').inner_text()
        click('#fileOk')
        locate('#fileDialog').wait_for(state='hidden')
        return json.loads((root / folder / 'Quayside.json').read_bytes())

    try:
        menu('SaveAs')
        click('#fileNewFolder')
        add_folder('City streets')
        type_project_name(page, 'Quayside')
        first = save_to('City streets')
        menu('SaveAs')
        page.wait_for_function('() => !document.querySelector("#fileOk").disabled')
        assert locate('#fileDestination').input_value() == 'City streets'
        click('#fileNewFolder')
        add_folder('Countryside')
        second = save_to('Countryside')
        assert first['id'] != second['id'] and first['output'] != second['output']
        menu('SaveAs')
        locate('#fileDestination').select_option('City streets')
        click('#fileOk')
        assert 'City streets/Quayside.json' in locate('#fileConfirm').inner_text()
        click('#fileCancel')
        menu('Manage')
        click('#managerNewFolder')
        add_folder('Tests')
        group = '#managerList [data-folder="Countryside"]'
        click(group + ' .foldertoggle')
        assert locate('#managerList .mrow').count() == 1
        locate('#managerSearch').fill('Countryside')
        assert 'Countryside' in locate(group + ' .foldertoggle').inner_text()
        assert locate(group + ' .foldertoggle').get_attribute('aria-expanded') == 'true'
        assert 'Quayside' in locate('#managerList .mrow').inner_text()
        locate('#managerSearch').fill('')
        assert locate('#managerList .mrow').count() == 1
        click(group + ' input')
        assert '1 selected' in locate('#managerCount').inner_text()
        click('#managerMove')
        locate('.folderdest', has_text='Tests').click()
        locate('#managerMessage button').wait_for()
        assert (root / 'Tests/Quayside.json').is_file()
        for width in (1280, 1024, 800):
            page.set_viewport_size(dict(width=width, height=820))
            overflow = locate('#managerForm').evaluate("""form => [...form.querySelectorAll('.folderbar,.pmleft,.pmbar,.pmside,.folderhead,.filetable')]
                .filter(el => el.scrollWidth > el.clientWidth + 2).map(el => el.className)""")
            assert not overflow, (width, overflow)
            if shots: locate('#managerForm').screenshot(path=shots / f'manager-{width}.png')
        click('#managerMessage button')
        page.wait_for_function('() => document.querySelector("#managerMessage").textContent.includes("moved back")')
        assert (root / 'Countryside/Quayside.json').is_file()
        click('#managerList [data-folder="Tests"] .folderedit')
        locate('.folderdialog button', has_text='Rename folder').click()
        add_folder('Drafts')
        click('#managerList [data-folder="Drafts"] .folderedit')
        locate('.folderdialog button', has_text='Remove folder').click()
        click('.folderdialog button.primary')
        locate('.folderdialog').wait_for(state='detached')
        assert not (root / 'Drafts').exists()
        click('#managerClose')
        (root / 'Countryside').rename(root / 'Fields')
        page.keyboard.press('Control+s')
        page.wait_for_function("viewer.project()?.revision === 2")
        saved = json.loads((root / 'Fields/Quayside.json').read_bytes())
        assert saved['id'] == second['id'] and saved['revision'] == 2
        assert not (root / 'Quayside.json').exists()
        menu('Load')
        locate('#fileList [data-folder="Fields"]').wait_for()
        assert 'Fields/Quayside.json' in locate('#filePath').inner_text()
        click('#fileList [data-folder="Fields"] .foldertoggle')
        locate('#fileName').fill('Quay')
        assert 'Fields/Quayside.json' in locate('#filePath').inner_text()
        assert locate('#fileList .foldertoggle').count() == 0
        assert locate('#fileList .filerow').count() == 2
        locate('#fileName').fill('')
        assert locate('#fileList [data-folder="Fields"] .foldertoggle').get_attribute('aria-expanded') == 'false'
        assert locate('#fileList .filerow').count() == 1
        if shots: locate('#fileForm').screenshot(path=shots / 'open.png')
        click('#fileCancel')
        assert not errors, errors
    except BaseException:
        print(errors, page.locator('body').inner_text()[-1000:])
        if shots: page.screenshot(path=shots / 'failure.png')
        raise
    finally:
        page.close()


class ProjectFolders(unittest.TestCase):
    def test_dialogs(self):
        shots = REPO / 'private' / 'shots' / 'project-folders-check'
        shots.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            cache = base / 'cache'
            cache.mkdir()
            port = 8799
            server, log = start_server(port, base, cache)
            try:
                with sync_playwright() as playwright:
                    browser = browser_choice.launch(playwright)
                    url = f'http://127.0.0.1:{port}/'
                    try:
                        check(browser, url, base / 'projects', shots)
                        errors = []
                        check_output_names(browser, url + '?map=URB_Bar', errors)
                        self.assertFalse(errors)
                    finally: browser_choice.close(browser)
            finally:
                stop_server(server, log, port)
