import Experience from "./components/Experience";

export default function Home() {
  return (
    <>
      <a className="skip" href="#air">Skip to the text</a>
      <header className="bar">
        <a href="#top" className="brand">Aether</a>
        <nav aria-label="Sections">
          <a href="#air">Air</a>
          <a href="#parts">Parts</a>
          <a href="#cockpit">Cockpit</a>
          <a href="#run">Run</a>
        </nav>
      </header>
      <Experience />
      <main>
        <section id="top" className="scene tall-title">
          <div data-text className="hold center">
            <h1>Aether 07</h1>
            <p className="hint">A single-seat racing car. Scroll to take it apart, then drive it.</p>
          </div>
        </section>

        <section id="air" className="scene">
          <div data-text className="hold top-left">
            <h2>First, the air</h2>
            <p>Every surface has one job: to tell the wind where to go. The lines follow the real skin of the car.</p>
          </div>
        </section>

        <section id="skin" className="scene">
          <div data-text className="hold left">
            <h2>Off with the skin</h2>
            <p>The engine cover, both side pods and the halo lift away. The paint runs from bare silver to blue, the way titanium changes as it gets hot.</p>
          </div>
        </section>

        <section id="parts" className="scene long">
          <div data-text className="hold bottom-left">
            <h2>Twenty-three parts</h2>
            <p>Wings, floor, suspension, wheels, driver. All of it was modelled for this page, down to the wheel nuts.</p>
          </div>
        </section>

        <section id="power" className="scene">
          <div data-text className="hold low">
            <div className="note">
              <h2>Where the heat starts</h2>
              <p>Two banks of three cylinders, gold exhaust pipes, one turbo. The gearbox sits behind and carries the rear suspension.</p>
            </div>
          </div>
        </section>

        <section id="cockpit" className="scene">
          <div data-text className="hold low">
            <div className="note">
              <h2>Your seat</h2>
              <p>This is what the driver sees: a wheel full of switches, and the halo in the middle of the road.</p>
            </div>
          </div>
        </section>

        <section id="lights" className="scene long">
          <div data-text className="hold low">
            <div className="note">
              <h2>Wait for it</h2>
              <p>Five red lights come on, one by one. You go when they go out.</p>
            </div>
          </div>
        </section>

        <section id="run" className="scene long">
          <div data-text className="hold top-left">
            <h2 className="speed"><span data-speed>330</span><small>km/h</small></h2>
            <p>The faster you go, the wider the number gets. Scroll back to brake.</p>
          </div>
        </section>

        <section id="finish" className="scene end">
          <div data-text className="hold center">
            <h2 className="big">Again?</h2>
            <p><a className="go" href="#top">Back to the start</a></p>
          </div>
          <footer>
            <p>Aether 07 is a design study. The car, its livery and its speed are invented, and it belongs to no racing team.</p>
            <p>Design and code by Ansar</p>
          </footer>
        </section>
      </main>
    </>
  );
}
