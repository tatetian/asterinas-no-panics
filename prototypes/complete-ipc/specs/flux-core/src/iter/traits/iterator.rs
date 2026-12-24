use flux_attrs::*;

defs! {
    fn default_iterator_size<T>(self: T) -> int;
    fn default_iterator_done<T>(self: T) -> bool;

    use crate::num::max;
}

#[extern_spec(core::iter)]
#[assoc(
    fn valid_item(self: Self, item: Self::Item) -> bool { true }
    fn size(self: Self) -> int { default_iterator_size(self) }
    fn done(self: Self) -> bool { default_iterator_done(self) }
    fn step(self: Self, other: Self) -> bool { true }
)]
trait Iterator {
    #[spec(
        fn(self: &mut Self[@curr_s]) -> Option<Self::Item>[!<Self as Iterator>::done(curr_s)]
        ensures self: Self[#next_s],
                <Self as Iterator>::step(curr_s, next_s),
                if <Self as Iterator>::done(curr_s) {
                    <Self as Iterator>::size(curr_s) == 0
                } else {
                    <Self as Iterator>::size(curr_s) > 0
                        && <Self as Iterator>::size(next_s) == <Self as Iterator>::size(curr_s) - 1
                }
    )]
    fn next(&mut self) -> Option<Self::Item>;

}
