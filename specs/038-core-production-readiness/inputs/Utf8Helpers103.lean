module
public import Utf8HelperSpec103
public import AsciiHelpers102
public import Utf8Helpers103Support
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace Utf8Helpers103

theorem first_byte_boundary : Utf8HelperSpec103.FirstByteBoundary := by
  exact Utf8Helpers103Support.first_byte_boundary

theorem prefix_boundary : Utf8HelperSpec103.PrefixBoundary := by
  exact Utf8Helpers103Support.prefix_boundary

theorem unsigned : Utf8HelperSpec103.Unsigned := by
  exact Utf8Helpers103Support.unsigned

theorem parts : Utf8HelperSpec103.Parts := by
  exact Utf8Helpers103Support.parts

end Utf8Helpers103
