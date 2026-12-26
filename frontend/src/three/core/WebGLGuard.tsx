import { Component, type ReactNode } from "react";
import { ArchitecturalCampusSvg } from "../../components/feedback/ArchitecturalCampusSvg";

interface Props {
  children: ReactNode;
  fallbackLabel?: string;
}

interface State {
  hasError: boolean;
}

export class WebGLGuard extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="relative w-full h-full overflow-hidden rounded-card bg-warm-ivory">
          <ArchitecturalCampusSvg className="w-full h-full object-cover" />
          <div className="absolute bottom-3 left-3 glass-3d-card rounded-full px-3 py-1 text-sm text-deep-teal">
            {this.props.fallbackLabel || "Static architectural preview"}
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export function isWebGLAvailable(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}
