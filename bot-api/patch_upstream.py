"""Apply the small MTProto bootstrap patch to the pinned official Bot API source."""
from pathlib import Path
import sys


CALLBACK = r'''
// tg-ws-proxy-ubuntu: enable networking only after the MTProto proxy is enabled.
class Client::TdOnTgWsProxyCallback final : public TdQueryCallback {
 public:
  explicit TdOnTgWsProxyCallback(Client *client) : client_(client) {}
  void on_result(object_ptr<td_api::Object> result) final {
    if (result->get_id() == td_api::error::ID) {
      LOG(ERROR) << "MTProto proxy initialization failed; refusing direct access";
      client_->close();
      return;
    }
    client_->send_request(
        make_object<td_api::setNetworkType>(make_object<td_api::networkTypeOther>()),
        td::make_unique<TdOnInitCallback>(client_));
  }
 private:
  Client *client_;
};

'''

BOOTSTRAP = r'''
      // These requests are queued by TDLib until initialization. Network is
      // disabled before adding the proxy and enabled only by its callback.
      const auto host = std::getenv("TGWS_MTPROXY_HOST");
      const auto port_text = std::getenv("TGWS_MTPROXY_PORT");
      const auto secret = std::getenv("TGWS_MTPROXY_SECRET");
      if (!host || !*host || !port_text || !secret || !*secret) {
        LOG(ERROR) << "MTProto proxy configuration is required";
        return close();
      }
      auto port = td::to_integer_safe<int32>(td::Slice(port_text));
      if (port.is_error() || port.ok() < 1 || port.ok() > 65535) {
        LOG(ERROR) << "Invalid MTProto proxy port";
        return close();
      }
      send_request(make_object<td_api::setNetworkType>(make_object<td_api::networkTypeNone>()),
                   td::make_unique<TdOnInitCallback>(this));
      send_request(make_object<td_api::addProxy>(
                       make_object<td_api::proxy>(host, port.ok(),
                           make_object<td_api::proxyTypeMtproto>(secret)),
                       true, "tg-ws-proxy-ubuntu"),
                   td::make_unique<TdOnTgWsProxyCallback>(this));
'''


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Pinned upstream source does not match patch; review required')
    return text.replace(old, new, 1)


def patch(root):
    header = root / 'telegram-bot-api/Client.h'
    source = root / 'telegram-bot-api/Client.cpp'
    header_text = replace_once(header.read_text(), '  class TdOnInitCallback;',
                               '  class TdOnInitCallback;\n  class TdOnTgWsProxyCallback;')
    source_text = replace_once(source.read_text(),
                               'class Client::TdOnGetUserProfilePhotosCallback final',
                               CALLBACK + 'class Client::TdOnGetUserProfilePhotosCallback final')
    source_text = replace_once(source_text,
                               '    case td_api::authorizationStateWaitTdlibParameters::ID: {',
                               '    case td_api::authorizationStateWaitTdlibParameters::ID: {' + BOOTSTRAP)
    header.write_text(header_text)
    source.write_text(source_text)


if __name__ == '__main__':
    patch(Path(sys.argv[1]))
