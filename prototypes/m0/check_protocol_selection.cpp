#include <cassert>
#include <cstdio>
#include <type_traits>
#include <variant>

#include "fake_optolink.h"
#include "optolink/optolink.h"

namespace optolink = esphome::vitohome::optolink;

enum class Protocol { P300, KW, GWG };
using P300 = optolink::OptolinkEngine<optolink::P300>;
using KW = optolink::OptolinkEngine<optolink::KW>;
using GWG = optolink::OptolinkEngine<optolink::GWG>;
using Engine = std::variant<std::monostate, P300, KW, GWG>;

struct CheckedUart : FakeOptolink {
  bool begin() {
    assert(!active);
    active = true;
    return FakeOptolink::begin();
  }

  void end() {
    assert(active);
    active = false;
    FakeOptolink::end();
  }

  bool active = false;
};

bool select_protocol(Engine &engine, CheckedUart &uart, Protocol protocol) {
  std::visit([](auto &previous) {
    if constexpr (!std::is_same_v<std::decay_t<decltype(previous)>, std::monostate>) {
      previous.end();
    }
  }, engine);
  switch (protocol) {
    case Protocol::P300:
      return engine.emplace<P300>(&uart).begin();
    case Protocol::KW:
      return engine.emplace<KW>(&uart).begin();
    case Protocol::GWG:
      return engine.emplace<GWG>(&uart).begin();
  }
  return false;
}

int main() {
  CheckedUart uart;
  Engine engine;
  for (Protocol protocol : {Protocol::P300, Protocol::KW, Protocol::GWG, Protocol::P300}) {
    if (!select_protocol(engine, uart, protocol)) {
      std::fputs("Could not start the selected engine\n", stderr);
      return 1;
    }
    assert(uart.active);
  }
  std::get<P300>(engine).end();
  assert(!uart.active);
  std::puts("P300 -> KW -> GWG -> P300: UART ownership and engine lifecycle OK");
}
