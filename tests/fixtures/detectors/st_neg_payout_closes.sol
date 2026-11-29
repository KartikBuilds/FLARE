// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract PayoutCloses {
    enum Phase { Open, Done }
    Phase public phase;
    address payable public winner;
    function bid() external payable { require(phase == Phase.Open); winner = payable(msg.sender); }
    function settle() external {
        require(phase == Phase.Open);
        phase = Phase.Done;
        (bool ok, ) = winner.call{value: address(this).balance}(""); require(ok);
    }
}
