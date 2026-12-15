class F { title() { return this; } body() { return this; } button() { return this; } textField() { return this; } dropdown() { return this; } slider() { return this; } toggle() { return this; } label() { return this; } divider() { return this; } header() { return this; } button1() { return this; } button2() { return this; } show() { return Promise.resolve({ canceled: true }); } }
export class ActionFormData extends F {} export class ModalFormData extends F {} export class MessageFormData extends F {}
export const FormCancelationReason = {};
