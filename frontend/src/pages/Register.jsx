import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import Logo from "../components/Logo";
import CameraCapture from "../components/CameraCapture";
import { useAuth } from "../store/auth";
import { toast } from "../store/toast";
import { postBlob, put } from "../lib/api";

/** Resize a picked image to a 1280 px wide JPEG, as the Settings page does. */
async function toJpeg(file) {
  const bmp = await createImageBitmap(file);
  const s = Math.min(1, 1280 / bmp.width);
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * s);
  c.height = Math.round(bmp.height * s);
  c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((res) => c.toBlob(res, "image/jpeg", 0.9));
}

const Field = ({ label, id, icon, error, hint, children }) => (
  <div>
    <label htmlFor={id} className="block font-label-md text-label-md mb-1">
      {label}
    </label>
    <div className={`field-wrap ${icon ? "pl-3.5" : ""} ${error ? "bad" : ""}`}>
      {children}
    </div>
    {error ? (
      <p className="mt-1.5 font-label-sm text-label-sm text-error">{error}</p>
    ) : (
      hint && (
        <p className="mt-1.5 font-label-sm text-label-sm text-ink-600">
          {hint}
        </p>
      )
    )}
  </div>
);

export default function Register() {
  const register = useAuth((s) => s.register);
  const [f, setF] = useState({ owner: "", shop: "", phone: "", password: "" });
  const [hasCam, setHasCam] = useState(true);
  const [terms, setTerms] = useState(false);
  const [show, setShow] = useState(false);
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [photo, setPhoto] = useState(null); // { blob, url }
  const [drag, setDrag] = useState(false);
  const [cam, setCam] = useState(false);
  const fileRef = useRef(null);
  const set = (k) => (e) => {
    setF((x) => ({
      ...x,
      [k]:
        k === "phone"
          ? e.target.value.replace(/\D/g, "").slice(0, 10)
          : e.target.value,
    }));
    setErrs((x) => ({ ...x, [k]: false }));
  };

  async function pick(file) {
    if (!file) return;
    try {
      const blob = await toJpeg(file);
      setPhoto({ blob, url: URL.createObjectURL(blob) });
    } catch {
      setError("That file is not an image.");
    }
  }
  const upload = () => {
    fileRef.current.removeAttribute("capture");
    fileRef.current.click();
  };
  function takePhoto() {
    if (navigator.mediaDevices?.getUserMedia) setCam(true);
    else {
      fileRef.current.setAttribute("capture", "user");
      fileRef.current.click();
    } // no live camera API: use the phone's camera app
  }
  function camClosed(reason) {
    setCam(false);
    if (reason === "blocked") {
      setError(
        "The camera could not be opened. Allow camera access in your browser, or use Upload.",
      );
    }
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    const next = {
      owner: !f.owner.trim(),
      shop: !f.shop.trim(),
      phone: f.phone.length !== 10,
      password: f.password.length < 6,
      terms: hasCam && !terms,
    };
    setErrs(next);
    if (Object.values(next).some(Boolean)) return;
    setBusy(true);
    let notice = "";
    try {
      await register(f, async () => {
        // The account exists now, so the photo can be saved. A missed face must not block the shop.
        // Voice-only shops are saved first so the Counter starts in the right mode.
        if (!hasCam) {
          try {
            await put("/api/settings", { has_camera: false });
          } catch {
            notice =
              "Your shop is ready, but the camera choice was not saved. You can set it in Settings.";
          }
          return;
        }
        if (!photo) return;
        try {
          await postBlob("/api/owner/face?replace=true", photo.blob);
        } catch (err) {
          notice = `Your shop is ready, but the photo was not saved: ${err.message} You can add it again in Settings.`;
        }
      });
      if (notice) setTimeout(() => toast(notice), 400);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-2 bg-background text-ink-900">
      <aside className="hidden lg:flex flex-col justify-between bg-tea-50 border-r border-hairline px-margin-desktop py-space-xl">
        <div>
          <Logo />
          <div className="mt-16 max-w-md">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-tea-100 text-primary font-label-sm text-label-sm">
              <Icon name="verified_user" className="text-[16px]" />
              Built for Indian kirana shops
            </span>
            <h2 className="mt-5 font-display-lg text-display-lg">
              Your voice-first counter assistant.
            </h2>
            <p className="mt-3 font-body-lg text-body-lg text-ink-600">
              Record udhaar and manage stock by speaking naturally, even during
              peak counter hours.
            </p>
          </div>
        </div>
        <div className="space-y-4 max-w-md">
          <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-tea-100 text-primary flex items-center justify-center shrink-0">
              <Icon name="mic" className="text-[20px]" />
            </div>
            <div>
              <p className="font-label-lg text-label-lg">
                Speaks your language
              </p>
              <p className="font-body-md text-body-md text-ink-600 mt-0.5">
                Hindi, Marathi, Tamil, English and more.
              </p>
            </div>
          </div>
          <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-gold-100 text-warning flex items-center justify-center shrink-0">
              <Icon name="task_alt" className="text-[20px]" />
            </div>
            <div>
              <p className="font-label-lg text-label-lg">
                You approve everything
              </p>
              <p className="font-body-md text-body-md text-ink-600 mt-0.5">
                Nothing is sent to customers until you say yes.
              </p>
            </div>
          </div>
        </div>
      </aside>

      {cam && (
        <CameraCapture
          onClose={camClosed}
          onCapture={async (blob) => {
            setCam(false);
            setError("");
            await pick(blob);
          }}
        />
      )}
      <main
        style={{ "--field-h": "48px" }}
        className="flex flex-col justify-center px-margin md:px-margin-desktop py-6 lg:py-8"
      >
        <div className="w-full max-w-[560px] mx-auto">
          <div className="mb-4 lg:hidden">
            <Logo />
          </div>
          <header className="mb-4">
            <h1 className="font-display-lg text-display-lg">
              Register your shop
            </h1>
            <p className="mt-1.5 font-body-lg text-body-lg text-ink-600">
              Create your shop owner account.
            </p>
          </header>
          {error && (
            <div
              role="alert"
              className="mb-4 rounded-xl px-4 py-3 bg-error-bg text-error font-body-md text-body-md flex gap-2.5 items-start"
            >
              <Icon name="error" className="text-[20px] mt-0.5" />
              <span>{error}</span>
            </div>
          )}
          <form onSubmit={submit} noValidate className="space-y-3.5">
            <fieldset>
              <legend className="font-label-md text-label-md mb-1.5">
                Do you have a CCTV or shop camera?{" "}
                <span className="text-ink-400 font-normal">
                  (change later in Settings)
                </span>
              </legend>
              <div
                className="grid grid-cols-2 gap-2.5"
                role="radiogroup"
                aria-label="Camera"
              >
                {[
                  [true, "videocam", "Yes, I have a camera"],
                  [false, "mic", "No camera"],
                ].map(([v, icon, t]) => (
                  <button
                    key={String(v)}
                    type="button"
                    role="radio"
                    aria-checked={hasCam === v}
                    onClick={() => setHasCam(v)}
                    className={`text-left px-3 min-h-[48px] rounded-[14px] border-[1.5px] transition flex items-center gap-2.5 ${hasCam === v ? "border-tea-600 bg-tea-50" : "border-strong-border bg-surface hover:bg-sunken"}`}
                  >
                    <Icon
                      name={icon}
                      className={`text-[22px] shrink-0 ${hasCam === v ? "text-primary" : "text-ink-400"}`}
                    />
                    <span className="font-label-md text-label-md">{t}</span>
                  </button>
                ))}
              </div>
            </fieldset>

            {hasCam && (
              <section
                aria-label="Profile picture"
                onDragOver={(e) => {
                  e.preventDefault();
                  setDrag(true);
                }}
                onDragLeave={() => setDrag(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDrag(false);
                  pick(e.dataTransfer.files[0]);
                }}
                className={`border-2 border-dashed rounded-[16px] bg-surface px-3.5 py-3 transition ${drag ? "bg-tea-50 border-tea-600" : "border-strong-border"}`}
              >
                <div className="flex items-center gap-3.5">
                  <div className="w-[60px] h-[60px] rounded-full bg-sunken border border-hairline flex items-center justify-center shrink-0 overflow-hidden">
                    {photo ? (
                      <img
                        src={photo.url}
                        alt="Your photo"
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Icon
                        name="person"
                        className="text-[28px] text-ink-400"
                      />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-label-lg text-label-lg">
                      {photo ? (
                        "Looking good!"
                      ) : (
                        <>
                          Add your photo{" "}
                          <span className="text-ink-400 font-normal">
                            (optional)
                          </span>
                        </>
                      )}
                    </p>

                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <input
                        ref={fileRef}
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => {
                          pick(e.target.files[0]);
                          e.target.value = "";
                        }}
                      />
                      <button
                        type="button"
                        onClick={upload}
                        className="min-h-[40px] px-3.5 rounded-[12px] bg-tea-100 text-primary font-label-md text-label-md inline-flex items-center gap-1.5 hover:bg-tea-50"
                      >
                        <Icon name="upload" className="text-[18px]" />
                        Upload
                      </button>
                      <button
                        type="button"
                        onClick={takePhoto}
                        className="min-h-[40px] px-3.5 rounded-[12px] bg-surface border border-strong-border font-label-md text-label-md inline-flex items-center gap-1.5 hover:bg-sunken"
                      >
                        <Icon name="photo_camera" className="text-[18px]" />
                        Take photo
                      </button>
                      {photo && (
                        <button
                          type="button"
                          onClick={() => setPhoto(null)}
                          className="min-h-[40px] px-3.5 rounded-[12px] border border-strong-border text-error font-label-md text-label-md hover:bg-error-bg"
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </section>
            )}

            <div className="grid sm:grid-cols-2 gap-3.5 items-start">
              <Field
                id="owner"
                label="Owner name"
                icon
                error={errs.owner && "Please enter your name."}
              >
                <Icon name="person" className="text-ink-400 text-[20px]" />
                <input
                  id="owner"
                  autoComplete="name"
                  maxLength={60}
                  placeholder="e.g. Meena Patil"
                  className="placeholder:text-ink-400"
                  value={f.owner}
                  onChange={set("owner")}
                />
              </Field>
              <Field
                id="shop"
                label="Shop name"
                icon
                error={errs.shop && "Please enter your shop name."}
              >
                <Icon name="storefront" className="text-ink-400 text-[20px]" />
                <input
                  id="shop"
                  autoComplete="organization"
                  maxLength={80}
                  placeholder="e.g. Meena Kirana Store"
                  className="placeholder:text-ink-400"
                  value={f.shop}
                  onChange={set("shop")}
                />
              </Field>
            </div>
            <div className="grid sm:grid-cols-2 gap-3.5 items-start">
              <Field
                id="phone"
                label="Mobile number"
                error={errs.phone && "Enter a 10-digit mobile number."}
                hint="Your login ID."
              >
                <span className="self-stretch inline-flex items-center px-3.5 bg-sunken border-r border-hairline text-ink-600 font-body-md-medium text-body-md-medium rounded-l-[12px]">
                  +91
                </span>
                <input
                  id="phone"
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  autoComplete="tel-national"
                  placeholder="98765 43210"
                  className="placeholder:text-ink-400"
                  value={f.phone}
                  onChange={set("phone")}
                />
              </Field>
              <Field
                id="pass"
                label="Create password"
                icon
                error={errs.password && "Use at least 6 characters."}
              >
                <Icon name="lock" className="text-ink-400 text-[20px]" />
                <input
                  id="pass"
                  type={show ? "text" : "password"}
                  autoComplete="new-password"
                  placeholder="Min. 6 characters"
                  className="placeholder:text-ink-400"
                  value={f.password}
                  onChange={set("password")}
                />
                <button
                  type="button"
                  onClick={() => setShow((v) => !v)}
                  aria-label={show ? "Hide password" : "Show password"}
                  className="mr-1.5 w-10 h-10 shrink-0 rounded-lg text-ink-600 hover:bg-sunken flex items-center justify-center"
                >
                  <Icon
                    name={show ? "visibility_off" : "visibility"}
                    className="text-[20px]"
                  />
                </button>
              </Field>
            </div>

            {hasCam && (
              <>
                <label className="min-h-[36px] flex items-center gap-3 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={terms}
                    onChange={(e) => {
                      setTerms(e.target.checked);
                      setErrs((x) => ({ ...x, terms: false }));
                    }}
                    className="w-5 h-5 rounded border-strong-border text-primary-container cursor-pointer"
                  />
                  <span className="font-body-md text-body-md text-ink-600">
                    I will save a customer's face only after they agree.
                  </span>
                </label>
                {errs.terms && (
                  <p className="-mt-2 font-label-sm text-label-sm text-error">
                    Please tick this to continue.
                  </p>
                )}
              </>
            )}
            <button
              type="submit"
              disabled={busy}
              className="w-full h-[50px] rounded-[14px] bg-primary-container text-on-primary font-label-lg text-label-lg hover:bg-primary active:scale-[0.99] transition ambient-card"
            >
              {busy ? "Creating your shop…" : "Create my shop"}
            </button>
          </form>
          <p className="mt-4 text-center font-body-md text-body-md text-ink-600">
            Already registered?{" "}
            <Link
              to="/login"
              className="text-tea-600 font-label-lg text-label-lg hover:underline ml-1"
            >
              Log in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
