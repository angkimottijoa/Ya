const F = class { constructor() { return new Proxy(this, { get: (t, k) => k === "show" ? () => Promise.resolve({ canceled: true, cancelationReason: "UserClosed" }) : k === "then" ? undefined : (...a) => new Proxy(this, { get: () => () => {} }) }); } };
export class ActionFormData { title() { return this; } body() { return this; } button() { return this; } header() { return this; } label() { return this; } divider() { return this; } show() { return Promise.resolve({ canceled: true, cancelationReason: "UserClosed" }); } }
export class ModalFormData extends ActionFormData { textField() { return this; } dropdown() { return this; } slider() { return this; } toggle() { return this; } submitButton() { return this; } }
export class MessageFormData extends ActionFormData { button1() { return this; } button2() { return this; } }
export const FormCancelationReason = { UserBusy: "UserBusy", UserClosed: "UserClosed" }; export const uiManager = { closeAllForms() {} };
