import os
import re
import sqlite3
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout

from kivymd.app import MDApp
from kivymd.toast import toast
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.list import OneLineAvatarIconListItem, ImageLeftWidget
from kivymd.uix.dialog import MDDialog
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.fitimage import FitImage

# ========== KV (UI) ==========
KV = r"""
#:import os os
#:import Window kivy.core.window.Window

<MainScreen@MDScreen>:
    name: 'main'

    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            id: topbar
            title: 'Contact Book'
            elevation: 8
            left_action_items: [['menu', lambda x: None]]
            right_action_items: [['plus', lambda x: app.show_add_contact()]]

        BoxLayout:
            size_hint_y: None
            height: dp(72)
            padding: dp(10)
            spacing: dp(10)

            MDTextField:
                id: search_field
                hint_text: 'Search by name / phone / email'
                on_text: app.search_contacts(self.text)
                mode: 'rectangle'
                size_hint_x: .78
                pos_hint: {"center_y": .5}

            MDRaisedButton:
                id: sort_btn
                text: 'Sort'
                size_hint_x: .22
                pos_hint: {"center_y": .5}
                on_release: app.open_sort_menu(self)

        # Main area: list on left, details (preview) on right for wide screens
        BoxLayout:
            id: main_area
            orientation: 'horizontal'
            spacing: dp(8)
            padding: dp(8)

            # Left: contact list
            BoxLayout:
                id: left_pane
                orientation: 'vertical'
                size_hint_x: None
                width: dp(340) if Window.width > dp(700) else Window.width
                elevation: 0

                MDCard:
                    size_hint_y: None
                    height: dp(56)
                    padding: dp(8)
                    md_bg_color: app.theme_cls.primary_light
                    radius: [12, 12, 12, 12]
                    elevation: 4
                    BoxLayout:
                        orientation: 'horizontal'
                        MDLabel:
                            text: "Contacts"
                            bold: True
                            valign: 'middle'
                            halign: 'left'
                            padding_x: dp(8)

                ScrollView:
                    do_scroll_x: False
                    MDList:
                        id: contacts_list
                        padding: dp(6)

            # Right: preview / detail area (collapses below on small screens)
            BoxLayout:
                id: right_pane
                orientation: 'vertical'
                padding: dp(8)
                spacing: dp(8)
                size_hint_x: 1

                # Detail card pinned to top
                MDCard:
                    id: detail_card
                    orientation: 'horizontal'
                    size_hint_y: None
                    height: dp(180)
                    padding: dp(12)
                    spacing: dp(12)
                    radius: [12, 12, 12, 12]
                    elevation: 6

                    # Photo area
                    MDCard:
                        id: photo_card
                        size_hint: None, None
                        size: dp(140), dp(140)
                        radius: [10,]
                        elevation: 6
                        md_bg_color: 1,1,1,1
                        FitImage:
                            id: detail_photo
                            source: 'data/logo/kivy-icon-256.png'
                            allow_stretch: True
                            keep_ratio: True

                    BoxLayout:
                        orientation: 'vertical'
                        padding: dp(4)
                        spacing: dp(6)

                        MDBoxLayout:
                            adaptive_height: True
                            MDLabel:
                                id: detail_name
                                text: 'Select a contact'
                                font_style: 'H5'
                                halign: 'left'
                                size_hint_x: .9

                            BoxLayout:
                                size_hint_x: .1
                                orientation: 'horizontal'
                                size_hint: None, None

                        MDLabel:
                            id: detail_phone
                            text: ''
                            theme_text_color: 'Secondary'
                            halign: 'left'
                        
                        MDLabel:
                            id: detail_email
                            text: ''
                            theme_text_color: 'Secondary'
                            halign: 'left'


                # Action buttons row under the card
                BoxLayout:
                    size_hint_y: None
                    height: dp(48)
                    spacing: dp(8)

                    MDRaisedButton:
                        text: 'Edit'
                        icon: 'pencil'
                        on_release: app.edit_contact_screen()
                        md_bg_color: app.theme_cls.primary_color

                    MDRaisedButton:
                        text: 'Delete'
                        icon: 'delete'
                        on_release: app.confirm_delete_contact()

                # Flexible area for notes or additional info
                ScrollView:
                    MDLabel:
                        text: ''
                        size_hint_y: None
                        height: self.texture_size[1]
                        markup: True

<ContactForm@BoxLayout>:
    orientation: 'vertical'
    spacing: dp(8)
    padding: dp(10)
    size_hint_y: None
    height: self.minimum_height
    MDTextField:
        id: name
        hint_text: 'Full name'
        required: True
        mode: "rectangle"
    MDTextField:
        id: phone
        hint_text: 'Phone (10 digits)'
        mode: "rectangle"
    MDTextField:
        id: email
        hint_text: 'Email (optional)'
        mode: "rectangle"
    BoxLayout:
        size_hint_y: None
        height: dp(48)
        spacing: dp(8)
        MDRaisedButton:
            text: 'Choose Photo'
            on_release: app.open_filechooser()
        MDRaisedButton:
            text: 'Clear Photo'
            on_release: app.clear_photo()
    MDLabel:
        id: photo_label
        text: root.photo if hasattr(root, 'photo') and root.photo else 'No photo selected'
        size_hint_y: None
        height: dp(24)

<ContactDetail@MDScreen>:
    name: 'detail'
    BoxLayout:
        orientation: 'vertical'
        padding: dp(10)
        spacing: dp(10)

        MDTopAppBar:
            title: 'Contact details'
            left_action_items: [['arrow-left', lambda x: app.back_to_main()]]
            right_action_items: [['pencil', lambda x: app.edit_contact_screen()],[ 'delete', lambda x: app.confirm_delete_contact()]]

        ScrollView:
            BoxLayout:
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(10)
                padding: dp(6)

                MDCard:
                    orientation: 'horizontal'
                    size_hint_y: None
                    height: dp(200)
                    padding: dp(12)
                    spacing: dp(12)
                    radius: [12, 12, 12, 12]
                    elevation: 8

                    MDCard:
                        size_hint: None, None
                        size: dp(160), dp(160)
                        radius: [10,]
                        elevation: 6
                        FitImage:
                            id: detail_photo_full
                            source: 'data/logo/kivy-icon-256.png'
                            allow_stretch: True
                            keep_ratio: True

                    BoxLayout:
                        orientation: 'vertical'
                        spacing: dp(8)
                        MDLabel:
                            id: detail_name_full
                            text: ''
                            font_style: 'H4'
                        MDLabel:
                            id: detail_phone_full
                            text: ''
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: detail_email_full
                            text: ''
                            theme_text_color: 'Secondary'

                # Extra spacer to keep content comfortable on tall windows
                Widget:
                    size_hint_y: None
                    height: dp(16)

ScreenManager:
    MainScreen:
    ContactDetail:
"""

# ========== Validators ==========
PHONE_RE = re.compile(r"^\d{10}$")
EMAIL_RE = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")

# ========== Database Helper ==========
class ContactDB:
    def __init__(self, path='contacts.db'):
        self.path = path
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self._setup()

    def _setup(self):
        cur = self.conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                email TEXT,
                photo TEXT
            )
        ''')
        self.conn.commit()

    def add_contact(self, name, phone, email, photo):
        cur = self.conn.cursor()
        cur.execute('INSERT INTO contacts (name, phone, email, photo) VALUES (?, ?, ?, ?)',
                    (name.strip(), phone.strip(), email.strip() if email else None, photo))
        self.conn.commit()
        return cur.lastrowid

    def update_contact(self, cid, name, phone, email, photo):
        cur = self.conn.cursor()
        cur.execute('UPDATE contacts SET name=?, phone=?, email=?, photo=? WHERE id=?',
                    (name.strip(), phone.strip(), email.strip() if email else None, photo, cid))
        self.conn.commit()

    def delete_contact(self, cid):
        cur = self.conn.cursor()
        cur.execute('DELETE FROM contacts WHERE id=?', (cid,))
        self.conn.commit()

    def get_contact(self, cid):
        cur = self.conn.cursor()
        cur.execute('SELECT id, name, phone, email, photo FROM contacts WHERE id=?', (cid,))
        return cur.fetchone()

    def list_contacts(self, term=None, order_by='name'):
        cur = self.conn.cursor()
        q = 'SELECT id, name, phone, email, photo FROM contacts'
        params = []
        if term:
            q += ' WHERE name LIKE ? OR phone LIKE ? OR email LIKE ?'
            like = f'%{term}%'
            params = [like, like, like]
        q += f' ORDER BY {order_by} COLLATE NOCASE'
        cur.execute(q, params)
        return cur.fetchall()

# ========== UI Helper (form) ==========
class ContactForm(BoxLayout):
    photo = StringProperty(None)

# ========== App ==========
class ContactBookApp(MDApp):
    def build(self):
        self.title = 'Contact Book'
        self.theme_cls.primary_palette = 'Blue'
        self.db = ContactDB()
        self.root = Builder.load_string(KV)

        # Create sort menu
        menu_items = [
            {"text": "Name", "on_release": lambda x="name": self.set_sort(x)},
            {"text": "Phone", "on_release": lambda x="phone": self.set_sort(x)},
        ]
        self.sort_menu = MDDropdownMenu(caller=None, items=menu_items, width_mult=3)

        self.load_contacts()
        return self.root

    def open_sort_menu(self, caller):
        self.sort_menu.caller = caller
        self.sort_menu.open()

    def set_sort(self, key):
        self.sort_key = key
        self.load_contacts()
        try:
            self.sort_menu.dismiss()
        except Exception:
            pass

    def load_contacts(self, term=None):
        order_by = getattr(self, 'sort_key', 'name')
        contacts = self.db.list_contacts(term=term, order_by=order_by)
        list_widget = self.root.get_screen('main').ids.contacts_list
        list_widget.clear_widgets()
        for cid, name, phone, email, photo in contacts:
            item = OneLineAvatarIconListItem(text=f"{name} — {phone}")
            item.contact_id = cid
            item.name = name
            item.photo = photo
            item.on_release = lambda cid=cid: self.open_contact(cid)
            img = ImageLeftWidget(source=photo if photo and os.path.exists(photo) else 'data/logo/kivy-icon-256.png')
            item.add_widget(img)
            list_widget.add_widget(item)

    def search_contacts(self, text):
        self.load_contacts(term=text.strip())

    # Add / Edit flows
    def show_add_contact(self):
        self.editing_id = None
        self.selected_photo = None
        self._show_contact_dialog('`')

    def edit_contact_screen(self):
        if not hasattr(self, 'editing_id') or not self.editing_id:
            toast('No contact selected')
            return
        row = self.db.get_contact(self.editing_id)
        if not row:
            toast('Contact not found')
            return
        cid, name, phone, email, photo = row
        self._show_contact_dialog('Edit contact', data={'id':cid,'name':name,'phone':phone,'email':email,'photo':photo})

    def _show_contact_dialog(self, title, data=None):
        form = ContactForm()
        if data:
            form.ids.name.text = data.get('name','')
            form.ids.phone.text = data.get('phone','')
            form.ids.email.text = data.get('email','') or ''
            form.photo = data.get('photo')
            self.selected_photo = data.get('photo')
            try:
                form.ids.photo_label.text = form.photo if form.photo else 'No photo selected'
            except Exception:
                pass
            self.editing_id = data.get('id')
        else:
            self.editing_id = None
            try:
                form.ids.photo_label.text = 'No photo selected'
            except Exception:
                pass
        self.dialog = MDDialog(title=title, type='custom', content_cls=form, buttons=[
            MDRaisedButton(text='Cancel', on_release=lambda x: self.dialog.dismiss()),
            MDRaisedButton(text='Save', on_release=lambda x: self._save_contact(form))
        ])
        self.dialog.open()

    def open_filechooser(self):
        try:
            from kivymd.uix.filemanager import MDFileManager
            if not hasattr(self, 'file_manager') or not self.file_manager:
                self.file_manager = MDFileManager(select_path=self._select_path, exit_manager=lambda *a: self.file_manager.close())
            self.file_manager.show(os.path.expanduser('~'))
        except Exception:
            toast('File manager not available')

    def _select_path(self, path):
        self.selected_photo = path
        try:
            self.dialog.content_cls.ids.photo_label.text = path
        except Exception:
            pass
        try:
            self.file_manager.close()
        except Exception:
            pass

    def clear_photo(self):
        self.selected_photo = None
        try:
            self.dialog.content_cls.ids.photo_label.text = 'No photo selected'
        except Exception:
            pass

    def _save_contact(self, form):
        name = form.ids.name.text.strip()
        phone = form.ids.phone.text.strip()
        email = form.ids.email.text.strip()
        # validations
        if not name:
            toast('Name is required')
            return
        if not PHONE_RE.match(phone):
            toast('Phone must be 10 digits')
            return
        if email and not EMAIL_RE.match(email):
            toast('Email is invalid')
            return
        try:
            if hasattr(self, 'editing_id') and self.editing_id:
                self.db.update_contact(self.editing_id, name, phone, email, getattr(self, 'selected_photo', None))
                toast('Contact updated')
            else:
                self.db.add_contact(name, phone, email, getattr(self, 'selected_photo', None))
                toast('Contact added')
        except sqlite3.IntegrityError:
            toast('Phone already exists')
            return
        self.dialog.dismiss()
        self.load_contacts()

    # Contact detail view (preview + full detail)
    def open_contact(self, cid):
        row = self.db.get_contact(cid)
        if not row:
            toast('Contact not found')
            return
        self.editing_id = cid
        cid, name, phone, email, photo = row

        # Update preview (right pane)
        try:
            scr_main = self.root.get_screen('main')
            scr_main.ids.detail_name.text = name
            scr_main.ids.detail_phone.text = f'Phone: {phone}'
            scr_main.ids.detail_email.text = f'Email: {email or "—"}'
            scr_main.ids.detail_photo.source = photo if photo and os.path.exists(photo) else 'data/logo/kivy-icon-256.png'
            scr_main.ids.detail_photo.reload()
            scr_main.ids.detail_photo.canvas.ask_update()

        except Exception:
            pass

        # Update full detail screen in case user navigates there
        try:
            scr = self.root.get_screen('detail')
            scr.ids.detail_name_full.text = name
            scr.ids.detail_phone_full.text = f'Phone: {phone}'
            scr.ids.detail_email_full.text = f'Email: {email or "—"}'
            scr.ids.detail_photo_full.source = photo if photo and os.path.exists(photo) else 'data/logo/kivy-icon-256.png'
            scr_main.ids.detail_photo.reload()
            scr_main.ids.detail_photo.canvas.ask_update()
        except Exception:
            pass

    def back_to_main(self):
        self.root.current = 'main'

    def confirm_delete_contact(self):
        if not hasattr(self, 'editing_id') or not self.editing_id:
            toast('No contact selected')
            return
        def do_delete(*args):
            self.db.delete_contact(self.editing_id)
            toast('Contact deleted')
            try:
                self.dialog.dismiss()
            except Exception:
                pass
            # reset preview
            try:
                scr_main = self.root.get_screen('main')
                scr_main.ids.detail_name.text = 'Select a contact'
                scr_main.ids.detail_phone.text = ''
                scr_main.ids.detail_email.text = ''
                scr_main.ids.detail_photo.source = 'data/logo/kivy-icon-256.png'
            except Exception:
                pass
            self.editing_id = None
            self.load_contacts()

        self.dialog = MDDialog(title='Delete', text='Are you sure you want to delete this contact?', buttons=[
            MDRaisedButton(text='Cancel', on_release=lambda x: self.dialog.dismiss()),
            MDRaisedButton(text='Delete', on_release=do_delete)
        ])
        self.dialog.open()

if __name__ == '__main__':
    ContactBookApp().run()
